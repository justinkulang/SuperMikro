"""
Branding Configuration Routes
Handles custom voucher branding settings
"""

from flask import Blueprint, request, jsonify, session
import json
import os
import logging

logger = logging.getLogger(__name__)

branding_bp = Blueprint('branding', __name__)

BRANDING_FILE = 'branding_config.json'

def get_branding_config():
    """Load branding configuration from file"""
    if os.path.exists(BRANDING_FILE):
        try:
            with open(BRANDING_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading branding config: {e}")
    
    # Return default branding
    return {
        'business_name': 'WiFi Access',
        'primary_color': '#007bff',
        'contact_phone': '+211 923 616 820',
        'contact_email': 'justinkulang@gmail.com',
        'business_website': '',
        'enabled': False
    }

def save_branding_config(config):
    """Save branding configuration to file"""
    try:
        with open(BRANDING_FILE, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"Error saving branding config: {e}")
        return False

@branding_bp.route('/api/branding/get', methods=['GET'])
def get_branding():
    """Get current branding configuration"""
    try:
        config = get_branding_config()
        return jsonify({'success': True, 'branding': config})
    except Exception as e:
        logger.error(f"Error getting branding: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@branding_bp.route('/api/branding/save', methods=['POST'])
def save_branding():
    """Save branding configuration"""
    try:
        data = request.json
        
        branding_config = {
            'business_name': data.get('business_name', 'WiFi Access'),
            'primary_color': data.get('primary_color', '#007bff'),
            'contact_phone': data.get('contact_phone', ''),
            'contact_email': data.get('contact_email', ''),
            'business_website': data.get('business_website', ''),
            'enabled': data.get('enabled', False)
        }
        
        if save_branding_config(branding_config):
            return jsonify({'success': True, 'message': 'Branding settings saved successfully'})
        else:
            return jsonify({'success': False, 'message': 'Failed to save branding settings'}), 500
            
    except Exception as e:
        logger.error(f"Error saving branding: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@branding_bp.route('/api/branding/reset', methods=['POST'])
def reset_branding():
    """Reset branding to defaults"""
    try:
        default_config = {
            'business_name': 'WiFi Access',
            'primary_color': '#007bff',
            'contact_phone': '+211 923 616 820',
            'contact_email': 'justinkulang@gmail.com',
            'business_website': '',
            'enabled': False
        }
        
        if save_branding_config(default_config):
            return jsonify({'success': True, 'message': 'Branding reset to defaults'})
        else:
            return jsonify({'success': False, 'message': 'Failed to reset branding'}), 500
            
    except Exception as e:
        logger.error(f"Error resetting branding: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
