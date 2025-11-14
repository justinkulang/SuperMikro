"""
Secure Configuration Management
Loads configuration from environment variables with fallback to config.json
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class SecureConfigLoader:
    """
    Secure configuration loader that prioritizes environment variables
    over config.json for sensitive data.
    """
    
    def __init__(self, config_file: str = 'config.json'):
        self.config_file = Path(config_file)
        self.config = self._load_config()
        self._log_config_source()
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration with priority:
        1. Environment variables (highest priority)
        2. config.json file
        3. Default values (lowest priority)
        """
        # Start with defaults
        config = self._get_default_config()
        
        # Load from config.json if exists (but don't create it)
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    file_config = json.load(f)
                    # Merge file config (but env vars will override)
                    self._deep_merge(config, file_config)
                    logger.info(f"Loaded configuration from {self.config_file}")
            except Exception as e:
                logger.warning(f"Could not load {self.config_file}: {e}")
        
        # Override with environment variables (highest priority)
        self._load_from_env(config)
        
        return config
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration values"""
        return {
            "mikrotik": {
                "host": "192.168.88.1",
                "port": 8728,
                "username": "admin",
                "password": "",
                "use_ssl": False,
                "hotspot_login_url": "http://hotspot.setup/login"
            },
            "server": {
                "host": "0.0.0.0",
                "port": 5000,
                "debug": False
            },
            "security": {
                "secret_key": None,
                "web_auth_enabled": False,
                "admin_username": "admin",
                "admin_password_hash": None,
                "session_cookie_secure": False,
                "permanent_session_lifetime": 3600
            },
            "rate_limiting": {
                "enabled": True,
                "per_minute": 60
            },
            "logging": {
                "level": "INFO",
                "file": "logs/app.log"
            }
        }
    
    def _load_from_env(self, config: Dict[str, Any]) -> None:
        """Load configuration from environment variables"""
        # MikroTik configuration
        if os.getenv('MIKROTIK_HOST'):
            config['mikrotik']['host'] = os.getenv('MIKROTIK_HOST')
        if os.getenv('MIKROTIK_PORT'):
            config['mikrotik']['port'] = int(os.getenv('MIKROTIK_PORT'))
        if os.getenv('MIKROTIK_USERNAME'):
            config['mikrotik']['username'] = os.getenv('MIKROTIK_USERNAME')
        if os.getenv('MIKROTIK_PASSWORD'):
            config['mikrotik']['password'] = os.getenv('MIKROTIK_PASSWORD')
            logger.info("Using MikroTik password from environment variable")
        if os.getenv('MIKROTIK_USE_SSL'):
            config['mikrotik']['use_ssl'] = os.getenv('MIKROTIK_USE_SSL').lower() == 'true'
        if os.getenv('HOTSPOT_LOGIN_URL'):
            config['mikrotik']['hotspot_login_url'] = os.getenv('HOTSPOT_LOGIN_URL')
        
        # Server configuration
        if os.getenv('SERVER_HOST'):
            config['server']['host'] = os.getenv('SERVER_HOST')
        if os.getenv('SERVER_PORT'):
            config['server']['port'] = int(os.getenv('SERVER_PORT'))
        if os.getenv('FLASK_ENV'):
            config['server']['debug'] = os.getenv('FLASK_ENV') == 'development'
        
        # Security configuration
        if os.getenv('SECRET_KEY'):
            config['security']['secret_key'] = os.getenv('SECRET_KEY')
        if os.getenv('WEB_AUTH_ENABLED'):
            config['security']['web_auth_enabled'] = os.getenv('WEB_AUTH_ENABLED').lower() == 'true'
        if os.getenv('ADMIN_USERNAME'):
            config['security']['admin_username'] = os.getenv('ADMIN_USERNAME')
        if os.getenv('ADMIN_PASSWORD_HASH'):
            config['security']['admin_password_hash'] = os.getenv('ADMIN_PASSWORD_HASH')
        if os.getenv('SESSION_COOKIE_SECURE'):
            config['security']['session_cookie_secure'] = os.getenv('SESSION_COOKIE_SECURE').lower() == 'true'
        if os.getenv('PERMANENT_SESSION_LIFETIME'):
            config['security']['permanent_session_lifetime'] = int(os.getenv('PERMANENT_SESSION_LIFETIME'))
        
        # Rate limiting
        if os.getenv('RATE_LIMIT_ENABLED'):
            config['rate_limiting']['enabled'] = os.getenv('RATE_LIMIT_ENABLED').lower() == 'true'
        if os.getenv('RATE_LIMIT_PER_MINUTE'):
            config['rate_limiting']['per_minute'] = int(os.getenv('RATE_LIMIT_PER_MINUTE'))
        
        # Logging
        if os.getenv('LOG_LEVEL'):
            config['logging']['level'] = os.getenv('LOG_LEVEL')
        if os.getenv('LOG_FILE'):
            config['logging']['file'] = os.getenv('LOG_FILE')
    
    def _deep_merge(self, base: Dict, update: Dict) -> None:
        """Deep merge update dict into base dict"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def _log_config_source(self) -> None:
        """Log where sensitive configuration is coming from"""
        if self.config['mikrotik']['password']:
            if os.getenv('MIKROTIK_PASSWORD'):
                logger.info("✓ MikroTik password loaded from environment variable (secure)")
            elif self.config_file.exists():
                logger.warning("⚠ MikroTik password loaded from config.json (less secure)")
            else:
                logger.warning("⚠ Using default/empty MikroTik password")
        else:
            logger.info("No MikroTik password configured")
    
    def get_config(self) -> Dict[str, Any]:
        """Get the full configuration"""
        return self.config
    
    def update_config(self, new_config: Dict[str, Any]) -> None:
        """
        Update configuration and save to config.json
        Note: This only updates config.json, not environment variables
        """
        if 'mikrotik' in new_config:
            self.config['mikrotik'].update(new_config['mikrotik'])
        if 'server' in new_config:
            self.config['server'].update(new_config['server'])
        
        # Save to config.json (but warn about sensitive data)
        if self.config['mikrotik'].get('password'):
            logger.warning("⚠ Saving password to config.json. Consider using environment variables instead.")
        
        self._save_to_file()
    
    def _save_to_file(self) -> None:
        """Save configuration to config.json"""
        try:
            # Create directory if it doesn't exist
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Save only mikrotik and server config (not security settings)
            save_config = {
                'mikrotik': self.config['mikrotik'],
                'server': self.config['server']
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(save_config, f, indent=4)
            logger.info(f"Configuration saved to {self.config_file}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
    
    def reset_mikrotik_config_to_defaults(self) -> None:
        """Reset MikroTik configuration to defaults"""
        default_config = self._get_default_config()
        self.config['mikrotik'] = default_config['mikrotik'].copy()
        
        # Don't override if environment variables are set
        self._load_from_env(self.config)
        
        # Save to file
        self._save_to_file()
        logger.info("MikroTik configuration reset to defaults")
    
    def get_sanitized_config(self) -> Dict[str, Any]:
        """
        Get configuration with sensitive data masked
        Useful for logging or displaying to users
        """
        sanitized = json.loads(json.dumps(self.config))  # Deep copy
        
        # Mask password
        if sanitized['mikrotik'].get('password'):
            sanitized['mikrotik']['password'] = '***HIDDEN***'
        
        # Mask secret key
        if sanitized.get('security', {}).get('secret_key'):
            sanitized['security']['secret_key'] = '***HIDDEN***'
        
        # Mask admin password hash
        if sanitized.get('security', {}).get('admin_password_hash'):
            sanitized['security']['admin_password_hash'] = '***HIDDEN***'
        
        return sanitized


# Convenience function for backward compatibility
def load_config(config_file: str = 'config.json') -> SecureConfigLoader:
    """Load configuration securely"""
    return SecureConfigLoader(config_file)
