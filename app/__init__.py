"""
Mikrotik Hotspot Manager - Modular Application
A professional Flask application for managing Mikrotik router hotspot users.
"""

from flask import Flask
from flask_cors import CORS
from flask_babel import Babel
import logging
import os
import sys

# Config is now loaded in main app.py using SecureConfigLoader
# from app.config import Config
try:
    from app.utils.security import setup_security
except ImportError:
    setup_security = None
    
try:
    from app.utils.logger import setup_logging
except ImportError:
    setup_logging = None

# Initialize extensions
babel = Babel()

def get_base_path():
    """Get base path for PyInstaller bundled app or normal script"""
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

def create_app(config_dict=None):
    """Application factory pattern"""
    app = Flask(__name__, 
                template_folder=os.path.join(get_base_path(), 'templates'),
                static_folder=os.path.join(get_base_path(), 'static'))
    
    # Load configuration from dict if provided
    if config_dict:
        app.config.update(config_dict)
    
    # Initialize extensions
    CORS(app)
    babel.init_app(app)
    
    # Setup logging
    if setup_logging:
        setup_logging(app)
    
    # Setup security
    if setup_security:
        setup_security(app)
    
    # Register blueprints
    from app.routes import auth
    from app.routes.dashboard import dashboard_bp
    
    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard_bp)
    
    # TODO: Register remaining blueprints when created
    # from app.routes import users, vouchers, analytics, admin, system
    # app.register_blueprint(users.bp, url_prefix='/api/users')
    # app.register_blueprint(vouchers.bp, url_prefix='/api/vouchers')
    # app.register_blueprint(analytics.bp, url_prefix='/api/analytics')
    # app.register_blueprint(admin.bp, url_prefix='/api/admin')
    # app.register_blueprint(system.bp, url_prefix='/api/system')
    
    # Register error handlers
    from app.utils.errors import register_error_handlers
    register_error_handlers(app)
    
    return app
