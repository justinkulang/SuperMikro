"""
Authentication and Authorization Routes
"""

from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, send_from_directory
import logging
import os

from app.services.mikrotik import get_mikrotik_service
from app.utils.security import SecurityManager
from app.config import MikrotikConfig

logger = logging.getLogger(__name__)

bp = Blueprint('auth', __name__)

# Initialize config
mikrotik_config = MikrotikConfig()


@bp.route('/')
def login_page():
    """Serve the login page"""
    return render_template('login.html')


@bp.route('/dashboard')
def dashboard():
    """Serve the main dashboard"""
    # Check if Mikrotik is configured
    config = mikrotik_config.get_mikrotik_config()
    if not config.get('password'):
        return redirect(url_for('auth.login_page'))
    
    return render_template('dashboard.html')


@bp.route('/api/connect', methods=['POST'])
@bp.route('/api/initial-connect', methods=['POST'])  # Legacy route for compatibility
def initial_connect():
    """Initial connection to Mikrotik router"""
    try:
        data = request.json
        
        # Validate input
        required_fields = ['host', 'username', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'message': f'Missing required field: {field}'
                }), 400
        
        # Update configuration
        new_config = {
            'mikrotik': {
                'host': SecurityManager.sanitize_input(data['host']),
                'port': int(data.get('port', 8728)),
                'username': SecurityManager.sanitize_input(data['username']),
                'password': data['password'],  # Don't sanitize password
                'use_ssl': data.get('use_ssl', False),
                'hotspot_login_url': data.get('hotspot_login_url', 'http://hotspot.setup/login')
            }
        }
        
        mikrotik_config.update_config(new_config)
        
        # Test connection
        service = get_mikrotik_service()
        success, message = service.test_connection()
        
        if success:
            session['authenticated'] = True
            session['mikrotik_connected'] = True
            logger.info(f"Successful connection to Mikrotik: {data['host']}")
            return jsonify({
                'success': True,
                'message': 'Connected successfully to Mikrotik router'
            })
        else:
            # Reset config on failure
            mikrotik_config.reset_mikrotik_config()
            return jsonify({
                'success': False,
                'message': f'Connection failed: {message}'
            }), 503
    
    except Exception as e:
        logger.error(f"Connection error: {e}")
        return jsonify({
            'success': False,
            'message': f'Connection error: {str(e)}'
        }), 500


@bp.route('/api/logout', methods=['POST'])
def logout():
    """Logout and reset configuration"""
    try:
        logger.info("Processing logout request")
        
        # Close Mikrotik connection
        service = get_mikrotik_service()
        service.close_connection()
        
        # Reset configuration
        mikrotik_config.reset_mikrotik_config()
        
        # Clear session
        session.clear()
        
        logger.info("User logged out successfully")
        return jsonify({
            'success': True,
            'message': 'Logged out successfully'
        })
    
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return jsonify({
            'success': False,
            'message': f'Logout error: {str(e)}'
        }), 500


@bp.route('/api/status', methods=['GET'])
def connection_status():
    """Check Mikrotik connection status"""
    try:
        service = get_mikrotik_service()
        success, message = service.test_connection()
        
        return jsonify({
            'success': success,
            'connected': success,
            'message': message
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'connected': False,
            'message': str(e)
        })


@bp.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('static', filename)
