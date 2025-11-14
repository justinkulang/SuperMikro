"""
Error handlers and custom exceptions
"""

from flask import jsonify, render_template
import logging

logger = logging.getLogger(__name__)


class MikrotikConnectionError(Exception):
    """Raised when connection to Mikrotik router fails"""
    pass


class ValidationError(Exception):
    """Raised when input validation fails"""
    pass


class AuthenticationError(Exception):
    """Raised when authentication fails"""
    pass


def register_error_handlers(app):
    """Register error handlers for the application"""
    
    @app.errorhandler(400)
    def bad_request(error):
        """Handle bad request errors"""
        logger.warning(f"Bad request: {error}")
        return jsonify({
            'success': False,
            'error': 'Bad Request',
            'message': str(error)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        """Handle unauthorized errors"""
        logger.warning(f"Unauthorized access attempt: {error}")
        return jsonify({
            'success': False,
            'error': 'Unauthorized',
            'message': 'Authentication required'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        """Handle forbidden errors"""
        logger.warning(f"Forbidden access attempt: {error}")
        return jsonify({
            'success': False,
            'error': 'Forbidden',
            'message': 'You do not have permission to access this resource'
        }), 403
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle not found errors"""
        logger.info(f"Resource not found: {error}")
        return jsonify({
            'success': False,
            'error': 'Not Found',
            'message': 'The requested resource was not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_server_error(error):
        """Handle internal server errors"""
        logger.error(f"Internal server error: {error}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Internal Server Error',
            'message': 'An unexpected error occurred. Please try again later.'
        }), 500
    
    @app.errorhandler(MikrotikConnectionError)
    def handle_mikrotik_error(error):
        """Handle Mikrotik connection errors"""
        logger.error(f"Mikrotik connection error: {error}")
        return jsonify({
            'success': False,
            'error': 'Mikrotik Connection Error',
            'message': str(error)
        }), 503
    
    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        """Handle validation errors"""
        logger.warning(f"Validation error: {error}")
        return jsonify({
            'success': False,
            'error': 'Validation Error',
            'message': str(error)
        }), 400
    
    @app.errorhandler(AuthenticationError)
    def handle_auth_error(error):
        """Handle authentication errors"""
        logger.warning(f"Authentication error: {error}")
        return jsonify({
            'success': False,
            'error': 'Authentication Error',
            'message': str(error)
        }), 401
