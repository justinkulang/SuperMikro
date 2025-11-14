"""
Security utilities for the application
"""
import secrets
import hashlib
import logging
from functools import wraps
from flask import request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SecurityManager:
    """Manages security features like authentication and rate limiting"""
    
    def __init__(self, config: dict):
        self.config = config
        self.rate_limit_store = {}  # Simple in-memory store (use Redis in production)
        self.failed_login_attempts = {}
    
    def generate_secret_key(self, length: int = 32) -> str:
        """Generate a secure random secret key"""
        return secrets.token_hex(length)
    
    def hash_password(self, password: str) -> str:
        """Hash a password securely"""
        return generate_password_hash(password, method='pbkdf2:sha256')
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        return check_password_hash(password_hash, password)
    
    def check_rate_limit(self, identifier: str, limit: int = 60, window: int = 60) -> bool:
        """
        Check if request is within rate limit
        
        Args:
            identifier: Unique identifier (IP address, user ID, etc.)
            limit: Maximum requests allowed
            window: Time window in seconds
        
        Returns:
            True if within limit, False if exceeded
        """
        now = datetime.now()
        
        # Clean old entries
        self._clean_rate_limit_store(window)
        
        # Get or create entry
        if identifier not in self.rate_limit_store:
            self.rate_limit_store[identifier] = []
        
        # Add current request
        self.rate_limit_store[identifier].append(now)
        
        # Count requests in window
        window_start = now - timedelta(seconds=window)
        recent_requests = [
            req_time for req_time in self.rate_limit_store[identifier]
            if req_time > window_start
        ]
        
        self.rate_limit_store[identifier] = recent_requests
        
        return len(recent_requests) <= limit
    
    def _clean_rate_limit_store(self, window: int) -> None:
        """Remove old entries from rate limit store"""
        cutoff = datetime.now() - timedelta(seconds=window * 2)
        
        for identifier in list(self.rate_limit_store.keys()):
            self.rate_limit_store[identifier] = [
                req_time for req_time in self.rate_limit_store[identifier]
                if req_time > cutoff
            ]
            
            # Remove empty entries
            if not self.rate_limit_store[identifier]:
                del self.rate_limit_store[identifier]
    
    def check_failed_login_attempts(self, identifier: str, max_attempts: int = 5, 
                                   lockout_minutes: int = 15) -> tuple[bool, int]:
        """
        Check if account is locked due to failed login attempts
        
        Returns:
            (is_locked, remaining_attempts)
        """
        now = datetime.now()
        
        if identifier not in self.failed_login_attempts:
            return False, max_attempts
        
        attempts = self.failed_login_attempts[identifier]
        
        # Check if lockout period has passed
        if attempts['locked_until'] and now < attempts['locked_until']:
            return True, 0
        
        # Reset if lockout period passed
        if attempts['locked_until'] and now >= attempts['locked_until']:
            self.failed_login_attempts[identifier] = {
                'count': 0,
                'locked_until': None
            }
            return False, max_attempts
        
        remaining = max_attempts - attempts['count']
        return False, max(0, remaining)
    
    def record_failed_login(self, identifier: str, max_attempts: int = 5, 
                           lockout_minutes: int = 15) -> None:
        """Record a failed login attempt"""
        now = datetime.now()
        
        if identifier not in self.failed_login_attempts:
            self.failed_login_attempts[identifier] = {
                'count': 0,
                'locked_until': None
            }
        
        self.failed_login_attempts[identifier]['count'] += 1
        
        # Lock account if max attempts reached
        if self.failed_login_attempts[identifier]['count'] >= max_attempts:
            self.failed_login_attempts[identifier]['locked_until'] = \
                now + timedelta(minutes=lockout_minutes)
            logger.warning(f"Account locked for {identifier} due to failed login attempts")
    
    def reset_failed_login_attempts(self, identifier: str) -> None:
        """Reset failed login attempts after successful login"""
        if identifier in self.failed_login_attempts:
            del self.failed_login_attempts[identifier]
    
    def sanitize_input(self, text: str, max_length: int = 1000) -> str:
        """
        Sanitize user input to prevent injection attacks
        
        Args:
            text: Input text to sanitize
            max_length: Maximum allowed length
        
        Returns:
            Sanitized text
        """
        if not text:
            return ""
        
        # Truncate to max length
        text = str(text)[:max_length]
        
        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', ';', '|', '`', '$']
        for char in dangerous_chars:
            text = text.replace(char, '')
        
        return text.strip()
    
    def validate_ip_address(self, ip: str) -> bool:
        """Validate IP address format"""
        import re
        pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if not re.match(pattern, ip):
            return False
        
        # Check each octet is 0-255
        octets = ip.split('.')
        return all(0 <= int(octet) <= 255 for octet in octets)
    
    def get_client_ip(self) -> str:
        """Get client IP address from request"""
        # Check for proxy headers
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr or 'unknown'


def require_auth(f):
    """Decorator to require authentication for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check if web auth is enabled
        from flask import current_app
        config = current_app.config.get('APP_CONFIG', {})
        
        if not config.get('security', {}).get('web_auth_enabled', False):
            return f(*args, **kwargs)
        
        # Check if user is authenticated
        if not session.get('authenticated'):
            return jsonify({
                'success': False,
                'message': 'Authentication required'
            }), 401
        
        return f(*args, **kwargs)
    return decorated_function


def rate_limit(limit: int = 60, window: int = 60):
    """
    Decorator to apply rate limiting to routes
    
    Args:
        limit: Maximum requests allowed
        window: Time window in seconds
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from flask import current_app
            
            # Get security manager
            security_manager = current_app.config.get('SECURITY_MANAGER')
            if not security_manager:
                return f(*args, **kwargs)
            
            # Check if rate limiting is enabled
            config = current_app.config.get('APP_CONFIG', {})
            if not config.get('rate_limiting', {}).get('enabled', True):
                return f(*args, **kwargs)
            
            # Get client identifier
            client_ip = security_manager.get_client_ip()
            
            # Check rate limit
            if not security_manager.check_rate_limit(client_ip, limit, window):
                logger.warning(f"Rate limit exceeded for {client_ip}")
                return jsonify({
                    'success': False,
                    'message': 'Rate limit exceeded. Please try again later.'
                }), 429
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def generate_secure_token(length: int = 32) -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(length)


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()



def setup_security(app):
    """
    Setup security features for Flask app
    
    Args:
        app: Flask application instance
    """
    # Get config from app
    app_config = app.config.get('APP_CONFIG', {})
    
    # Initialize security manager if not already done
    if not app.config.get('SECURITY_MANAGER'):
        security_manager = SecurityManager(app_config)
        app.config['SECURITY_MANAGER'] = security_manager
    
    # Set secure session cookie settings
    security_config = app_config.get('security', {})
    if security_config.get('session_cookie_secure'):
        app.config['SESSION_COOKIE_SECURE'] = True
        app.config['SESSION_COOKIE_HTTPONLY'] = True
        app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    
    # Set permanent session lifetime
    if security_config.get('permanent_session_lifetime'):
        from datetime import timedelta
        app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(
            seconds=security_config['permanent_session_lifetime']
        )
    
    return app
