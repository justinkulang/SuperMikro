"""Mikrotik Hotspot User Management Backend - v2
Major overhaul with a redesigned UI, profile management, filtered exports, QR codes, and more."""
from flask import Flask, render_template, request, jsonify, send_from_directory, g, redirect, url_for
from flask_cors import CORS
from flask_babel import Babel, get_locale, _ # Re-add get_locale
import librouteros
from librouteros.exceptions import TrapError
import socket
import json
import os
import sys
import logging
import random
import string
import re
import math
import io
import csv
import time
from flask import Response
import base64
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import Revenue Service
try:
    from app.services.revenue import RevenueService
    revenue_service = RevenueService()
    REVENUE_TRACKING_ENABLED = True
    logger.info("Revenue tracking enabled")
except Exception as e:
    REVENUE_TRACKING_ENABLED = False
    logger.warning(f"Revenue tracking disabled: {e}")

# --- Graceful Dependency Handling ---
# Attempt to import WeasyPrint for PDF export
try:
    from weasyprint import HTML as WeasyHTML
    WEASYPRINT_AVAILABLE = True
    logger.info("WeasyPrint library loaded successfully. PDF export is enabled.")
except (ImportError, OSError) as e:
    WEASYPRINT_AVAILABLE = False
    logger.warning("="*50)
    logger.warning("WeasyPrint could not be loaded. PDF export will be disabled.")
    logger.warning(f"Error: {e}")
    logger.warning("This is likely due to missing GTK+ system dependencies.")
    logger.warning("Please follow the installation steps for your OS:")
    logger.warning("https://doc.weasyprint.org/stable/first_steps.html#installation")
    logger.warning("="*50)


# Attempt to import qrcode for QR generation

babel = Babel() # Define Babel instance here

try:
    import qrcode
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.moduledrawers import RoundedModuleDrawer
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False
    logger.warning("qrcode library not found. QR codes on vouchers will be disabled.")
    logger.warning("To enable this feature, please install it: pip install qrcode[pil]")


app = Flask(__name__)
CORS(app)

# Timeout and file handling configuration (Fix for PDF generation timeout)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# Increase socket timeout for long operations (PDF generation)
import socket
socket.setdefaulttimeout(300)  # 5 minutes timeout

# Language configuration
app.config['LANGUAGES'] = ['en', 'ar', 'fr']
app.config['BABEL_DEFAULT_LOCALE'] = 'en'
app.config['BABEL_TRANSLATION_DIRECTORIES'] = 'translations'

babel.init_app(app) # Initialize Babel with app context here

# Security configuration
# Set Flask secret key for session management
secret_key = os.getenv('SECRET_KEY')
if secret_key:
    app.secret_key = secret_key
    logger.info("✓ Flask SECRET_KEY configured from environment")
else:
    # Generate a temporary key for development (not secure for production!)
    import secrets
    app.secret_key = secrets.token_hex(32)
    logger.warning("⚠️  No SECRET_KEY in environment! Using temporary key.")
    logger.warning("   Generate one with: python -c 'import secrets; print(secrets.token_hex(32))'")
    logger.warning("   Add it to .env file: SECRET_KEY=<generated-key>")

# Store config in app context for access in routes
app.config['APP_CONFIG'] = None  # Will be set after config_loader is initialized

# Initialize security manager (if available)
try:
    from app.utils.security import SecurityManager
    # Will be initialized after app_config is loaded
    SECURITY_MANAGER = None
    logger.info("✓ Security utilities available")
except ImportError:
    SECURITY_MANAGER = None
    logger.warning("⚠️  Security utilities not available")

# @babel.localeselector
# def get_locale_func():
#     # Try to get the language from the user's browser settings
#     # Ensure request context is available or handle appropriately if called outside request
#     if request:
#         return request.accept_languages.best_match(app.config['LANGUAGES'])
#     return app.config['BABEL_DEFAULT_LOCALE'] # Fallback

def get_base_path():
    """ Get base path for PyInstaller bundled app or normal script """
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.dirname(__file__))

# Import secure configuration loader
try:
    from app.config import SecureConfigLoader
    config_loader = SecureConfigLoader()
    logger.info("✓ Using SecureConfigLoader (environment variables supported)")
except ImportError as e:
    logger.warning(f"Could not import SecureConfigLoader: {e}")
    logger.warning("Falling back to basic configuration")
    # Fallback to basic config if import fails
    class BasicConfigLoader:
        def __init__(self):
            self.config = self._load_config()
        
        def _load_config(self):
            default_config = {
                "mikrotik": {
                    "host": os.getenv("MIKROTIK_HOST", "192.168.88.1"),
                    "port": int(os.getenv("MIKROTIK_PORT", "8728")),
                    "username": os.getenv("MIKROTIK_USERNAME", "admin"),
                    "password": os.getenv("MIKROTIK_PASSWORD", ""),
                    "use_ssl": os.getenv("MIKROTIK_USE_SSL", "false").lower() == "true",
                    "hotspot_login_url": os.getenv("HOTSPOT_LOGIN_URL", "http://hotspot.setup/login")
                },
                "server": {
                    "host": os.getenv("SERVER_HOST", "0.0.0.0"),
                    "port": int(os.getenv("SERVER_PORT", "5000")),
                    "debug": os.getenv("FLASK_ENV", "development") == "development"
                }
            }
            return default_config
        
        def get_config(self):
            return self.config
        
        def update_config(self, new_config):
            if 'mikrotik' in new_config:
                self.config['mikrotik'].update(new_config['mikrotik'])
            if 'server' in new_config:
                self.config['server'].update(new_config['server'])
        
        def reset_mikrotik_config_to_defaults(self):
            self.config['mikrotik'] = {
                "host": "192.168.88.1",
                "port": 8728,
                "username": "admin",
                "password": "",
                "use_ssl": False,
                "hotspot_login_url": "http://hotspot.setup/login"
            }
    
    config_loader = BasicConfigLoader()

# Get configuration
app_config = config_loader.get_config()

# Store config in Flask app context
app.config['APP_CONFIG'] = app_config

# Initialize security manager with config
if SECURITY_MANAGER is not None:
    try:
        from app.utils.security import SecurityManager
        security_manager = SecurityManager(app_config)
        app.config['SECURITY_MANAGER'] = security_manager
        logger.info("✓ Security manager initialized")
    except Exception as e:
        logger.warning(f"Could not initialize security manager: {e}")
        app.config['SECURITY_MANAGER'] = None
else:
    app.config['SECURITY_MANAGER'] = None

# Log configuration source (sanitized)
if hasattr(config_loader, 'get_sanitized_config'):
    sanitized = config_loader.get_sanitized_config()
    logger.info(f"Configuration loaded: MikroTik={sanitized['mikrotik']['host']}:{sanitized['mikrotik']['port']}")
else:
    logger.info(f"Configuration loaded: MikroTik={app_config['mikrotik']['host']}:{app_config['mikrotik']['port']}")

# Define exempt endpoints that do not require a Mikrotik connection
EXEMPT_ENDPOINTS = {'login_page', 'initial_connect', 'static'} # 'static' is Flask's default for static files

@app.before_request
def require_mikrotik_connection():
    logger.debug(f"before_request: endpoint='{request.endpoint}', path='{request.path}'")
    # If the requested endpoint is exempt, do nothing.
    if request.endpoint in EXEMPT_ENDPOINTS:
        logger.debug(f"before_request: Endpoint '{request.endpoint}' is exempt. Allowing request.")
        return
    
    # For specific file requests that might not have typical endpoints (e.g. favicon.ico)
    # This is a bit of a catch-all; ideally, static assets are handled by 'static' endpoint.
    # This check should ideally be more specific or rely on Flask's static handling.
    if '.' in request.path and not request.endpoint: # request.endpoint might be None for unhandled paths
        logger.debug(f"before_request: Path '{request.path}' appears to be a file request and has no specific endpoint. Allowing.")
        return

    logger.debug(f"before_request: Endpoint '{request.endpoint}' requires Mikrotik connection check.")
    # Try to establish a connection. get_mikrotik_api will return None on failure.
    api = get_mikrotik_api() 
    if api is None:
        logger.warning(f"No active Mikrotik connection for endpoint '{request.endpoint}'. API is None. Redirecting to login.")
        # Using url_for with the function name of the route
        return redirect(url_for('login_page')) 
        # The 'login_page' is the function name for the @app.route('/') route.
    else:
        logger.debug(f"before_request: Mikrotik API obtained for endpoint '{request.endpoint}'. Allowing request.")
        # Explicitly return None, which means the request is allowed to proceed.
        # Not returning anything (implicit None) is the standard way.
        return


@app.route('/api/logout', methods=['POST'])
def logout():
    global app_config
    logger.info("Processing logout request.")
    config_loader.reset_mikrotik_config_to_defaults()
    app_config = config_loader.get_config() # Reload global app_config to reflect reset state
    
    # Optionally, clear the connection from 'g' if it exists, though
    # it will be cleared on next request context anyway.
    if 'mikrotik_api' in g:
        g.pop('mikrotik_api', None)
    if 'mikrotik_connection' in g:
        # Attempt to close if it's a real connection object
        conn_to_close = g.pop('mikrotik_connection', None)
        if conn_to_close and hasattr(conn_to_close, 'close'):
            try:
                conn_to_close.close()
                logger.info("Closed active Mikrotik connection from 'g' during logout.")
            except Exception as e:
                logger.error(f"Error closing connection from 'g' during logout: {e}")

    logger.info("User logged out, Mikrotik configuration reset to defaults.")
    return jsonify({'success': True, 'message': _('Logged out successfully.')})

def _generate_vouchers_page_html(vouchers: list, hotspot_login_url: str, include_print_button: bool = True, template: str = 'default', branding: dict = None) -> str:
    html_parts = ["""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Hotspot Vouchers</title>
        <style>
            @page {
                size: A4 portrait;
                margin: 5mm;
            }
            body {
                margin: 0;
                padding: 0;
                font-family: 'Segoe UI', Arial, sans-serif;
                background-color: #f4f4f9;
                color: #333333;
                -webkit-print-color-adjust: exact; 
            }
            .print-button-container {
                text-align: center;
                padding: 20px;
            }
            .print-button {
                padding: 12px 25px;
                background-color: #007bff;
                color: #fff;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                cursor: pointer;
                transition: background-color 0.2s;
            }
            .print-button:hover {
                background-color: #0056b3;
            }
            .voucher-page {
                width: 210mm;
                height: 297mm;
                padding: 3mm;
                box-sizing: border-box;
                page-break-after: always;
            }
            .voucher-table {
                width: 100%;
                height: 100%;
                border-collapse: separate;
                border-spacing: 0;
                table-layout: fixed;
            }
            .voucher-table td {
                width: 50mm;
                height: 26mm;
                padding: 0;
                margin: 0;
                border: 1px dashed #666 !important;
                vertical-align: top;
            }
            .voucher {
                width: 100%;
                height: 100%;
                background-color: #fff;
                box-sizing: border-box;
                page-break-inside: avoid;
                font-family: Arial, sans-serif;
                font-size: 7pt;
            }
            .voucher-header {
                background-color: #fff;
                color: #007bff;
                border-bottom: 0.5px solid #007bff;
                padding: 1mm;
                text-align: center;
                font-weight: bold;
                font-size: 6pt;
                line-height: 1.2;
            }
            .voucher-content {
                padding: 2mm;
            }
            .voucher-details {
                width: 100%;
                font-size: 5.5pt; 
                color: #000000;
            }
            .voucher-details p {
                margin: 0.5mm 0;
                line-height: 1.3;
            }
            .voucher-details strong { 
                color: #333;
                font-weight: 600;
                font-size: 5pt;
            }
            .voucher-details span { 
                font-family: 'Courier New', monospace;
                color: #000000;
                background-color: #f8f9fa;
                border: 0.5px solid #007bff;
                padding: 0.5mm 1mm;
                font-weight: bold;
                font-size: 6pt; 
                display: inline-block;
                line-height: 1.3;
            }
            .voucher-details .info-line {
                font-size: 5pt;
                color: #555;
                margin: 0.3mm 0;
                line-height: 1.2;
            }
            .voucher-footer { 
                font-size: 4pt; 
                color: #555; 
                text-align: center;
                padding: 0.5mm;
                border-top: 0.5px solid #eee;
                line-height: 1.2;
            }

            @media print {
                @page {
                    size: A4 portrait;
                    margin: 3mm;
                }
                body { 
                    margin: 0; 
                    padding: 0; 
                    background-color: #fff;
                }
                .print-button-container { 
                    display: none; 
                }
                .voucher-page {
                    width: 210mm;
                    height: 297mm;
                    padding: 3mm;
                    page-break-after: always;
                }
                .voucher-table {
                    width: 100%;
                    height: 100%;
                    border-collapse: separate;
                    border-spacing: 0;
                }
                .voucher-table td {
                    width: 50mm;
                    height: 26mm;
                    border: 1px dashed #666 !important;
                    -webkit-print-color-adjust: exact;
                    print-color-adjust: exact;
                }
                .voucher {
                    width: 100%;
                    height: 100%;
                    font-size: 7pt;
                    page-break-inside: avoid;
                }
                .voucher-header {
                    font-size: 6pt;
                    padding: 1mm;
                    line-height: 1.2;
                }
                .voucher-content {
                    padding: 2mm;
                }
                .voucher-header {
                    font-size: 6pt;
                    padding: 1mm;
                    min-height: 4mm;
                    line-height: 1;
                }
                .voucher-details {
                    font-size: 5.5pt;
                    gap: 0.5mm;
                }
                .voucher-details span {
                    font-size: 6pt !important;
                    font-weight: bold;
                    color: #000000 !important;
                    background-color: #ffffff !important;
                    border: 0.5px solid #000000 !important;
                    padding: 0.5mm 1mm !important;
                    line-height: 1.2;
                    text-align: center;
                    display: inline-block;
                    margin: 0.2mm 0;
                }
                .voucher-details .info-line {
                    font-size: 5pt;
                    color: #555;
                    margin: 0.3mm 0;
                }
                .voucher-footer {
                    font-size: 4pt;
                    padding: 0.5mm;
                    min-height: 3mm;
                    line-height: 1;
                }
            }
        </style>
    </head>
    <body>
    """]

    if include_print_button:
        html_parts.append("""
        <div class="print-button-container">
            <button class="print-button" onclick="window.print();">🖨️ Print Vouchers</button>
        </div>
        """)

    # Load branding once for all vouchers
    if not branding:
        branding = get_branding_config()
    
    # Determine branding settings
    if branding and branding.get('business_name'):
        header_content = branding.get('business_name', 'WiFi Access')
        header_color = branding.get('primary_color', '#007bff')
        contact_phone = branding.get('contact_phone', '')
        contact_email = branding.get('contact_email', '')
        business_website = branding.get('business_website', '')
    else:
        # Template-based header (fallback)
        if template == 'business':
            header_content = "🏢 Business WiFi"
            header_color = "#2c3e50"
        elif template == 'cafe':
            header_content = "☕ Cafe WiFi"
            header_color = "#8b4513"
        elif template == 'hotel':
            header_content = "🏨 Hotel WiFi"
            header_color = "#1e3a8a"
        elif template == 'modern':
            header_content = "WiFi Access"
            header_color = "#6c5ce7"
        elif template == 'colorful':
            header_content = "🌈 Free WiFi"
            header_color = "#fd79a8"
        else:  # default
            header_content = "📶 The IT Dad"
            header_color = "#007bff"
        
        # Set default contact info for templates
        contact_phone = '+211 923 616 820'
        contact_email = 'justinkulang@gmail.com'
        business_website = ''
    
    # Build contact footer
    contact_parts = []
    if contact_phone:
        contact_parts.append(f"📞 {contact_phone}")
    if contact_email:
        contact_parts.append(f"✉️ {contact_email}")
    if business_website:
        contact_parts.append(f"🌐 {business_website}")
    contact_footer = " | ".join(contact_parts) if contact_parts else "📞 +211 923 616 820 | ✉️ justinkulang@gmail.com"
    
    # Generate vouchers in table format (4 columns x 11 rows = 44 per page)
    html_parts.append('<div class="voucher-page"><table class="voucher-table">')
    
    for i in range(0, len(vouchers), 4):  # Process 4 vouchers per row
        html_parts.append('<tr>')
        for j in range(4):  # 4 columns
            if i + j < len(vouchers):
                voucher = vouchers[i + j]
                username = voucher.get('username', 'N/A')
                password = voucher.get('password', 'N/A')
                profile = voucher.get('profile', 'N/A')
                price = voucher.get('price', 'N/A')
                validity = voucher.get('validity', 'N/A')
                
                html_parts.append(f"""
                <td>
                    <div class="voucher">
                        <div class="voucher-header" style="color: {header_color}; border-bottom-color: {header_color};">{header_content}</div>
                        <div class="voucher-content">
                            <p style="margin: 0.5mm 0; line-height: 1.3;"><strong style="color: #333; font-size: 5pt;">User:</strong> <span style="font-family: 'Courier New', monospace; color: #000; background-color: #f8f9fa; border: 0.5px solid #007bff; padding: 0.5mm 1mm; font-weight: bold; font-size: 6pt; display: inline-block;">{username}</span></p>
                            <p style="margin: 0.5mm 0; line-height: 1.3;"><strong style="color: #333; font-size: 5pt;">Pass:</strong> <span style="font-family: 'Courier New', monospace; color: #000; background-color: #f8f9fa; border: 0.5px solid #007bff; padding: 0.5mm 1mm; font-weight: bold; font-size: 6pt; display: inline-block;">{password}</span></p>
                            <p style="margin: 0.3mm 0; font-size: 5pt; color: #555; line-height: 1.2;"><strong>Profile:</strong> {profile}</p>
                            <p style="margin: 0.3mm 0; font-size: 5pt; color: #555; line-height: 1.2;"><strong>Price:</strong> {price} | <strong>Valid:</strong> {validity}</p>
                        </div>
                        <div class="voucher-footer">{contact_footer}</div>
                    </div>
                </td>
                """)
            else:
                html_parts.append('<td></td>')  # Empty cell
        html_parts.append('</tr>')
    
    html_parts.append("</table></div></body></html>")
    return ''.join(html_parts)
@app.route('/api/vouchers/view_batch_html', methods=['POST'])
def view_batch_vouchers_html():
    try:
        vouchers_json = request.form.get('vouchers_json', '[]')
        hotspot_login_url = request.form.get('hotspot_login_url', '')
        vouchers = json.loads(vouchers_json)

        if not vouchers:
            return Response("No voucher data provided.", mimetype='text/html', status=400)
        
        html_content = _generate_vouchers_page_html(vouchers, hotspot_login_url, include_print_button=True)
        return Response(html_content, mimetype='text/html')

    except json.JSONDecodeError:
        logger.error("Failed to decode vouchers_json from form data.")
        return Response("Invalid voucher data provided.", mimetype='text/html', status=400)
    except Exception as e:
        logger.error(f"Error generating voucher HTML view: {e}")
        return Response(f"An error occurred while generating vouchers: {e}", mimetype='text/html', status=500)

def _generate_vouchers_pdf_reportlab(vouchers: list, hotspot_login_url: str, branding: dict = None) -> bytes:
    """Generate PDF using ReportLab as fallback when WeasyPrint fails"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        import io
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=3*mm, leftMargin=3*mm, 
                              topMargin=3*mm, bottomMargin=3*mm)
        
        # Get branding info or use defaults
        if branding and branding.get('business_name'):
            header_text = branding.get('business_name', 'WiFi Access')
            contact_phone = branding.get('contact_phone', '')
            contact_email = branding.get('contact_email', '')
            business_website = branding.get('business_website', '')
        else:
            header_text = "WiFi Access"
            contact_phone = '+211 923 616 820'
            contact_email = 'justinkulang@gmail.com'
            business_website = ''
        
        # Create styles
        styles = getSampleStyleSheet()
        voucher_style = ParagraphStyle(
            'VoucherStyle',
            parent=styles['Normal'],
            fontSize=8,
            leading=9,
            alignment=1,  # Center alignment
            spaceAfter=2,
        )
        
        # Create voucher data for table (4 columns x 11 rows = 44 vouchers per page)
        story = []
        voucher_data = []
        
        for i in range(0, len(vouchers), 4):  # Process 4 vouchers per row
            row = []
            for j in range(4):
                if i + j < len(vouchers):
                    voucher = vouchers[i + j]
                    username = voucher.get('username', 'N/A')
                    password = voucher.get('password', 'N/A')
                    profile = voucher.get('profile', 'N/A')
                    price = voucher.get('price', 'N/A')
                    validity = voucher.get('validity', 'N/A')
                    
                    # Build contact info line
                    contact_parts = []
                    if contact_phone:
                        contact_parts.append(f"📞 {contact_phone}")
                    if contact_email:
                        contact_parts.append(f"✉️ {contact_email}")
                    if business_website:
                        contact_parts.append(f"🌐 {business_website}")
                    contact_line = " | ".join(contact_parts) if contact_parts else "WiFi Voucher"
                    
                    # Create compact text content with branding
                    voucher_text = f"{header_text}\nUser: {username}\nPass: {password}\nProfile: {profile} | Price: {price}\nValid: {validity}\n{contact_line}"
                    row.append(voucher_text)
                else:
                    row.append("")  # Empty cell
            voucher_data.append(row)
        
        # Create table with vouchers
        if voucher_data:
            # Calculate dimensions for 44 vouchers (4x11 grid) - optimized for A4
            col_width = 48*mm  # 48mm per voucher
            row_height = 25*mm  # 25mm per voucher
            
            table = Table(voucher_data, colWidths=[col_width]*4, rowHeights=[row_height]*len(voucher_data))
            table.setStyle(TableStyle([
                ('BORDER', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 5),  # Smaller font for compact vouchers with more info
                ('LEFTPADDING', (0, 0), (-1, -1), 1*mm),
                ('RIGHTPADDING', (0, 0), (-1, -1), 1*mm),
                ('TOPPADDING', (0, 0), (-1, -1), 1*mm),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1*mm),
            ]))
            story.append(table)
        
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()
        
    except ImportError:
        raise Exception("ReportLab not available for PDF generation")
    except Exception as e:
        raise Exception(f"ReportLab PDF generation failed: {e}")

@app.route('/api/vouchers/generate-advanced', methods=['POST'])
def generate_advanced_vouchers():
    """Generate vouchers with advanced customization options."""
    try:
        data = request.json
        count = int(data.get('count', 10))
        prefix = data.get('prefix', 'GUEST')
        start_number = int(data.get('start_number', 1))
        password_length = int(data.get('password_length', 8))
        username_format = data.get('username_format', 'prefix_number')
        username_length = int(data.get('username_length', 8))
        password_type = data.get('password_type', 'mixed')
        profile = data.get('profile', 'default')
        template = data.get('template', 'default')
        expiry = data.get('expiry', '')
        data_limit = data.get('data_limit', '')
        include_qr = data.get('include_qr', True)
        branding = data.get('branding', {})
        price = data.get('price', '0')  # Add price parameter
        
        if count > 100:
            return jsonify({'success': False, 'message': _('Maximum 100 vouchers can be generated at once.')}), 400
        
        generated_vouchers = []
        created_count = 0
        failed_count = 0
        
        # Character sets for different password types
        char_sets = {
            'numeric': string.digits,
            'alphabetic': string.ascii_letters,
            'uppercase': string.ascii_uppercase,
            'lowercase': string.ascii_lowercase,
            'mixed': string.ascii_letters + string.digits,
            'symbols': string.ascii_letters + string.digits + '!@#$%^&*'
        }
        
        password_chars = char_sets.get(password_type, char_sets['mixed'])
        
        for i in range(count):
            try:
                # Generate username based on format
                if username_format == 'prefix_number':
                    username = f"{prefix}{start_number + i:03d}"
                elif username_format == 'random_alpha':
                    username = ''.join(random.choices(string.ascii_uppercase, k=username_length))
                elif username_format == 'random_numeric':
                    username = ''.join(random.choices(string.digits, k=username_length))
                elif username_format == 'random_mixed':
                    username = ''.join(random.choices(string.ascii_uppercase + string.digits, k=username_length))
                else:
                    username = f"{prefix}{start_number + i:03d}"
                
                # Generate password with specified type
                password = ''.join(random.choices(password_chars, k=password_length))
                
                # Create user in Mikrotik
                api = get_mikrotik_api()
                if not api:
                    failed_count += 1
                    continue
                
                try:
                    # Prepare user data
                    user_data = {
                        'name': username,
                        'password': password,
                        'profile': profile
                    }
                    
                    # Add time limit if specified
                    if expiry:
                        user_data['limit-uptime'] = expiry
                    
                    # Add data limit if specified  
                    if data_limit:
                        user_data['limit-bytes-total'] = data_limit
                    
                    # Store price in comment field for revenue tracking on activation
                    if price and price != '0':
                        user_data['comment'] = f"PRICE:{price}"
                    
                    # Add user to Mikrotik
                    api.path('ip', 'hotspot', 'user').add(**user_data)
                    
                    # NOTE: Revenue is now tracked on activation, not creation
                    # This ensures accurate revenue reporting based on actual usage
                    
                    generated_vouchers.append({
                        'username': username,
                        'password': password,
                        'profile': profile,
                        'expiry': expiry,
                        'data_limit': data_limit,
                        'template': template,
                        'branding': branding,
                        'price': price,
                        'validity': expiry if expiry else 'N/A'
                    })
                    created_count += 1
                    
                except Exception as e:
                    logger.error(f"Failed to create user {username}: {e}")
                    failed_count += 1
                finally:
                    api.close()
                    
            except Exception as e:
                logger.error(f"Error generating voucher {i+1}: {e}")
                failed_count += 1
        
        message = f"Generated {created_count} vouchers successfully"
        if failed_count > 0:
            message += f", {failed_count} failed"
        
        return jsonify({
            'success': True,
            'message': message,
            'vouchers': generated_vouchers,
            'created_count': created_count,
            'failed_count': failed_count
        })
        
    except Exception as e:
        logger.error(f"Error in advanced voucher generation: {e}")
        return jsonify({'success': False, 'message': _('An error occurred while generating vouchers.')}), 500

# ===== BRANDING CONFIGURATION ROUTES =====
BRANDING_FILE = 'branding_config.json'

def get_branding_config():
    """Load branding configuration from file"""
    if os.path.exists(BRANDING_FILE):
        try:
            with open(BRANDING_FILE, 'r') as f:
                config = json.load(f)
                # Only return branding if enabled
                if config.get('enabled', False):
                    return config
        except Exception as e:
            logger.error(f"Error loading branding config: {e}")
    return None

def save_branding_config(config):
    """Save branding configuration to file"""
    try:
        with open(BRANDING_FILE, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"Error saving branding config: {e}")
        return False

@app.route('/branding')
def branding_page():
    """Serve the branding configuration page"""
    return send_from_directory('.', 'branding_config.html')

@app.route('/revenue')
def revenue_page():
    """Serve the revenue dashboard page"""
    return send_from_directory('.', 'revenue_dashboard.html')

# ============================================
# Dashboard Stats API
# ============================================

@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """Get comprehensive dashboard statistics"""
    try:
        # Get user statistics using the existing service
        users = router_os_service.get_hotspot_users()
        
        active_users = [u for u in users if u.get('disabled') != 'true']
        disabled_users = [u for u in users if u.get('disabled') == 'true']
        
        # Get active sessions
        sessions = router_os_service.get_active_sessions()
        
        # Get revenue statistics
        revenue_today = 0
        revenue_week = 0
        revenue_month = 0
        revenue_total = 0
        
        if REVENUE_TRACKING_ENABLED:
            try:
                revenue_today = revenue_service.get_today_revenue()
                revenue_week = revenue_service.get_week_revenue()
                revenue_month = revenue_service.get_month_revenue()
                revenue_total = revenue_service.get_total_revenue()
            except Exception as e:
                logger.error(f"Error getting revenue stats: {e}")
        
        # Calculate data usage
        total_data_used = 0
        upload_today = 0
        download_today = 0
        
        for session_data in sessions:
            try:
                bytes_in = int(session_data.get('download', 0))
                bytes_out = int(session_data.get('upload', 0))
                total_data_used += bytes_in + bytes_out
                upload_today += bytes_out
                download_today += bytes_in
            except:
                pass
        
        avg_data_per_user = total_data_used / len(users) if users else 0
        
        # Get system information
        try:
            system_resource = router_os_service.get_system_resources()
        except:
            system_resource = {}
        
        # Get recent activity
        recent_activity = []
        if REVENUE_TRACKING_ENABLED:
            try:
                recent_revenues = revenue_service.get_recent_records(limit=5)
                for record in recent_revenues:
                    recent_activity.append({
                        'type': 'revenue_recorded',
                        'message': f"Revenue recorded: ${record.get('total_amount', 0)} for {record.get('username', 'Unknown')}",
                        'timestamp': record.get('timestamp', '')
                    })
            except Exception as e:
                logger.error(f"Error getting recent activity: {e}")
        
        # Add recent sessions to activity
        for session in sessions[:5]:
            recent_activity.append({
                'type': 'session_started',
                'message': f"User {session.get('user', 'Unknown')} connected",
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')
            })
        
        # Sort by timestamp
        recent_activity.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        recent_activity = recent_activity[:10]
        
        # Parse uptime
        uptime_str = system_resource.get('uptime', '0s')
        uptime_seconds = parse_uptime(uptime_str)
        
        # Calculate memory percentage
        try:
            total_memory = int(system_resource.get('total-memory', 0))
            free_memory = int(system_resource.get('free-memory', 0))
            memory_percentage = round(((total_memory - free_memory) / total_memory * 100), 1) if total_memory > 0 else 0
        except:
            memory_percentage = 0
        
        stats = {
            'users': {
                'total': len(users),
                'active': len(active_users),
                'disabled': len(disabled_users),
                'new_today': 0,  # Would need database tracking
                'expiring_soon': 0  # Would need time limit parsing
            },
            'sessions': {
                'active': len(sessions)
            },
            'revenue': {
                'today': revenue_today,
                'week': revenue_week,
                'month': revenue_month,
                'total': revenue_total
            },
            'data': {
                'total_used': total_data_used,
                'avg_per_user': avg_data_per_user,
                'upload_today': upload_today,
                'download_today': download_today
            },
            'system': {
                'model': system_resource.get('board-name', 'Unknown'),
                'uptime': uptime_seconds,
                'cpu_load': system_resource.get('cpu-load', 0),
                'memory_usage': memory_percentage
            },
            'recent_activity': recent_activity
        }
        
        return jsonify({'success': True, 'stats': stats})
        
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def parse_uptime(uptime_str):
    """Parse Mikrotik uptime string to seconds"""
    try:
        seconds = 0
        current_num = ''
        
        for char in str(uptime_str):
            if char.isdigit():
                current_num += char
            elif char in ['w', 'd', 'h', 'm', 's']:
                if current_num:
                    num = int(current_num)
                    if char == 'w':
                        seconds += num * 604800
                    elif char == 'd':
                        seconds += num * 86400
                    elif char == 'h':
                        seconds += num * 3600
                    elif char == 'm':
                        seconds += num * 60
                    elif char == 's':
                        seconds += num
                    current_num = ''
        
        return seconds
    except:
        return 0

# ============================================
# PWA Routes
# ============================================

@app.route('/manifest.json')
def serve_manifest():
    """Serve PWA manifest file"""
    return send_from_directory('.', 'manifest.json', mimetype='application/manifest+json')

@app.route('/sw.js')
def serve_service_worker():
    """Serve service worker file"""
    return send_from_directory('.', 'sw.js', mimetype='application/javascript')

@app.route('/offline.html')
def serve_offline():
    """Serve offline page"""
    return send_from_directory('.', 'offline.html')

@app.route('/api/branding/get', methods=['GET'])
def get_branding():
    """Get current branding configuration"""
    try:
        if os.path.exists(BRANDING_FILE):
            with open(BRANDING_FILE, 'r') as f:
                config = json.load(f)
        else:
            config = {
                'business_name': 'WiFi Access',
                'primary_color': '#007bff',
                'contact_phone': '+211 923 616 820',
                'contact_email': 'justinkulang@gmail.com',
                'business_website': '',
                'enabled': False
            }
        return jsonify({'success': True, 'branding': config})
    except Exception as e:
        logger.error(f"Error getting branding: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/branding/save', methods=['POST'])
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
            logger.info(f"Branding saved: {branding_config}")
            return jsonify({'success': True, 'message': 'Branding settings saved successfully'})
        else:
            return jsonify({'success': False, 'message': 'Failed to save branding settings'}), 500
    except Exception as e:
        logger.error(f"Error saving branding: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/branding/reset', methods=['POST'])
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

# ===== REVENUE TRACKING ROUTES =====

@app.route('/api/revenue/summary', methods=['GET'])
def get_revenue_summary():
    """Get revenue summary"""
    try:
        if not REVENUE_TRACKING_ENABLED:
            return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 500
        
        summary = revenue_service.get_revenue_summary()
        return jsonify({'success': True, 'data': summary})
    except Exception as e:
        logger.error(f"Error getting revenue summary: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/revenue/record', methods=['POST'])
def record_sale():
    """Record a voucher sale"""
    try:
        if not REVENUE_TRACKING_ENABLED:
            return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 500
        
        data = request.json
        username = data.get('username', '')
        profile = data.get('profile', 'default')
        quantity = int(data.get('quantity', 1))
        payment_method = data.get('payment_method', 'cash')
        notes = data.get('notes', '')
        
        sale = revenue_service.record_sale(
            username=username,
            profile=profile,
            quantity=quantity,
            payment_method=payment_method,
            notes=notes
        )
        
        return jsonify({'success': True, 'sale': sale})
    except Exception as e:
        logger.error(f"Error recording sale: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/revenue/by-profile', methods=['GET'])
def get_revenue_by_profile():
    """Get revenue breakdown by profile"""
    try:
        if not REVENUE_TRACKING_ENABLED:
            return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 500
        
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        data = revenue_service.get_revenue_by_profile(start_date, end_date)
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        logger.error(f"Error getting revenue by profile: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/revenue/trend', methods=['GET'])
def get_revenue_trend():
    """Get daily revenue trend"""
    try:
        if not REVENUE_TRACKING_ENABLED:
            return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 500
        
        days = int(request.args.get('days', 7))
        trend = revenue_service.get_daily_revenue_trend(days)
        return jsonify({'success': True, 'data': trend})
    except Exception as e:
        logger.error(f"Error getting revenue trend: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/revenue/pricing', methods=['GET'])
def get_pricing():
    """Get pricing configuration"""
    try:
        if not REVENUE_TRACKING_ENABLED:
            return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 500
        
        return jsonify({'success': True, 'pricing': revenue_service.pricing})
    except Exception as e:
        logger.error(f"Error getting pricing: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/users/import-csv', methods=['POST'])
def import_users_from_csv():
    """Import users from CSV file."""
    try:
        if 'csv_file' not in request.files:
            return jsonify({'success': False, 'message': _('No CSV file provided.')}), 400
        
        file = request.files['csv_file']
        if file.filename == '':
            return jsonify({'success': False, 'message': _('No file selected.')}), 400
        
        # Read CSV content
        csv_content = file.read().decode('utf-8')
        csv_reader = csv.reader(io.StringIO(csv_content))
        
        imported_count = 0
        failed_count = 0
        errors = []
        
        api = get_mikrotik_api()
        if not api:
            return jsonify({'success': False, 'message': _('Unable to connect to Mikrotik router.')}), 500
        
        try:
            for row_num, row in enumerate(csv_reader, 1):
                if len(row) < 2:  # Skip empty or invalid rows
                    continue
                
                try:
                    username = row[0].strip()
                    password = row[1].strip()
                    profile = row[2].strip() if len(row) > 2 else 'default'
                    comment = row[3].strip() if len(row) > 3 else ''
                    
                    if not username or not password:
                        errors.append(f"Row {row_num}: Username and password required")
                        failed_count += 1
                        continue
                    
                    # Create user in Mikrotik
                    user_data = {
                        'name': username,
                        'password': password,
                        'profile': profile
                    }
                    
                    if comment:
                        user_data['comment'] = comment
                    
                    api.path('ip', 'hotspot', 'user').add(**user_data)
                    
                    # Auto-record revenue
                    if REVENUE_TRACKING_ENABLED:
                        try:
                            revenue_service.record_sale(
                                username=username,
                                profile=profile,
                                quantity=1,
                                payment_method='cash',
                                notes='Imported from CSV'
                            )
                        except Exception as rev_error:
                            logger.warning(f"Failed to record revenue for {username}: {rev_error}")
                    
                    imported_count += 1
                    
                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")
                    failed_count += 1
        
        finally:
            api.close()
        
        message = f"Imported {imported_count} users successfully"
        if failed_count > 0:
            message += f", {failed_count} failed"
        
        return jsonify({
            'success': True,
            'message': message,
            'imported_count': imported_count,
            'failed_count': failed_count,
            'errors': errors[:10]  # Limit error messages
        })
        
    except Exception as e:
        logger.error(f"Error importing CSV: {e}")
        return jsonify({'success': False, 'message': _('An error occurred while importing CSV.')}), 500



@app.route('/api/vouchers/generate-sequential', methods=['POST'])
def generate_sequential_vouchers():
    """Generate sequential vouchers with custom numbering."""
    try:
        data = request.json
        count = int(data.get('count', 10))
        prefix = data.get('prefix', 'USER')
        start_number = int(data.get('start_number', 1))
        password_length = int(data.get('password_length', 8))
        profile = data.get('profile', 'default')
        time_limit = data.get('time_limit', '')
        data_limit = data.get('data_limit', '')
        
        if count > 100:
            return jsonify({'success': False, 'message': _('Maximum 100 vouchers can be generated at once.')}), 400
        
        generated_vouchers = []
        created_count = 0
        failed_count = 0
        
        for i in range(count):
            # Generate sequential username
            username = f"{prefix}{start_number + i:04d}"  # e.g., USER0001, USER0002
            
            # Generate random password
            password = ''.join(random.choices(string.ascii_uppercase + string.digits, k=password_length))
            
            # Prepare user data
            user_data = {
                'name': username,
                'password': password,
                'profile': profile
            }
            
            if time_limit:
                user_data['limit-uptime'] = time_limit
            if data_limit:
                user_data['limit-bytes-total'] = data_limit
            
            # Create user in Mikrotik
            success, message = router_os_service.create_hotspot_user(user_data)
            
            if success:
                generated_vouchers.append({
                    'username': username,
                    'password': password,
                    'profile': profile,
                    'time_limit': time_limit,
                    'data_limit': data_limit
                })
                created_count += 1
            else:
                failed_count += 1
                logger.warning(f"Failed to create user {username}: {message}")
        
        return jsonify({
            'success': True,
            'message': _('Generated {0} vouchers successfully. {1} failed.').format(created_count, failed_count),
            'vouchers': generated_vouchers,
            'created_count': created_count,
            'failed_count': failed_count
        })
        
    except Exception as e:
        logger.error(f"Error generating sequential vouchers: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while generating vouchers.')}), 500

@app.route('/api/vouchers/view_batch_html_custom', methods=['POST'])
def view_batch_vouchers_html_custom():
    """Generate HTML vouchers with custom template."""
    try:
        vouchers_json = request.form.get('vouchers_json', '[]')
        hotspot_login_url = request.form.get('hotspot_login_url', '')
        template = request.form.get('template', 'default')
        vouchers = json.loads(vouchers_json)

        if not vouchers:
            return Response("No voucher data provided.", mimetype='text/html', status=400)
        
        html_content = _generate_vouchers_page_html(vouchers, hotspot_login_url, include_print_button=True, template=template)
        return Response(html_content, mimetype='text/html')

    except json.JSONDecodeError:
        logger.error("Failed to decode vouchers_json from form data.")
        return Response("Invalid voucher data provided.", mimetype='text/html', status=400)
    except Exception as e:
        logger.error(f"Error generating custom voucher HTML view: {e}")
        return Response(f"An error occurred while generating vouchers: {e}", mimetype='text/html', status=500)

@app.route('/api/vouchers/download_batch_pdf', methods=['POST'])
def download_batch_vouchers_pdf():
    try:
        logger.info("=== PDF Download Request Received ===")
        vouchers_json = request.form.get('vouchers_json', '[]')
        hotspot_login_url = request.form.get('hotspot_login_url', '')
        voucher_settings_json = request.form.get('voucher_settings', '{}')
        
        logger.info(f"Vouchers JSON length: {len(vouchers_json)}")
        logger.info(f"Settings JSON length: {len(voucher_settings_json)}")
        
        vouchers = json.loads(vouchers_json)
        voucher_settings = json.loads(voucher_settings_json)
        
        template = voucher_settings.get('template', 'default')
        branding = voucher_settings.get('branding', {})
        
        logger.info(f"Number of vouchers: {len(vouchers)}")
        logger.info(f"Template: {template}")
        logger.info(f"Branding type: {type(branding)}")
        logger.info(f"Branding value: {branding}")
        logger.info(f"Branding keys: {list(branding.keys()) if branding else 'None'}")
        if branding:
            logger.info(f"Branding business_name: {branding.get('business_name')}")
            logger.info(f"Branding primary_color: {branding.get('primary_color')}")
            logger.info(f"Branding contact_phone: {branding.get('contact_phone')}")
            logger.info(f"Branding contact_email: {branding.get('contact_email')}")

        if not vouchers:
            logger.warning("No voucher data provided")
            return jsonify({'success': False, 'message': 'No voucher data provided.'}), 400
        
        pdf_file = None
        
        # If custom branding is provided, use WeasyPrint for full styling support
        if branding and branding.get('business_name') and WEASYPRINT_AVAILABLE:
            try:
                logger.info("Custom branding detected, using WeasyPrint for full styling...")
                html_content = _generate_vouchers_page_html(vouchers, hotspot_login_url, include_print_button=False, template=template, branding=branding)
                html_doc = WeasyHTML(string=html_content, base_url=request.url_root)
                pdf_file = html_doc.write_pdf()
                logger.info("WeasyPrint PDF generation successful with custom branding")
            except Exception as e:
                logger.warning(f"WeasyPrint PDF generation failed: {e}, falling back to ReportLab")
                pdf_file = None
        
        # Try ReportLab if WeasyPrint wasn't used or failed (now supports custom branding)
        if pdf_file is None:
            try:
                logger.info("Attempting PDF generation with ReportLab...")
                pdf_file = _generate_vouchers_pdf_reportlab(vouchers, hotspot_login_url, branding)
                logger.info("ReportLab PDF generation successful")
            except Exception as e:
                logger.warning(f"ReportLab PDF generation failed: {e}")
                pdf_file = None
        
        # If both methods failed
        if pdf_file is None:
            logger.error("PDF generation failed with both ReportLab and WeasyPrint")
            return jsonify({'success': False, 'message': 'PDF generation failed with both methods'}), 500
        
        logger.info(f"PDF generated successfully, size: {len(pdf_file)} bytes")
        return Response(
            pdf_file,
            mimetype="application/pdf",
            headers={"Content-disposition": "attachment; filename=vouchers_batch.pdf"}
        )
        
    except json.JSONDecodeError:
        logger.error("Failed to decode vouchers_json for PDF export.")
        return jsonify({'success': False, 'message': 'Invalid voucher data provided for PDF export.'}), 400
    except Exception as e:
        logger.error(f"Error generating voucher PDF: {e}")
        return jsonify({'success': False, 'message': f'An unexpected error occurred during PDF generation: {str(e)}'}), 500

def get_mikrotik_api():
    """Establishes and returns a single Mikrotik API connection per request."""
    logger.debug(f"get_mikrotik_api: Current Mikrotik config host from module-level app_config: {app_config['mikrotik'].get('host')}")
    if 'mikrotik_api' not in g:
        logger.debug("get_mikrotik_api: 'mikrotik_api' not in g. Attempting new connection.")
        # Fetch the latest config directly from the loader instance for new connections
        current_loaded_config = config_loader.get_config() 
        mikrotik_config = current_loaded_config['mikrotik']
        logger.debug(f"get_mikrotik_api: Using host from config_loader.get_config(): {mikrotik_config.get('host')}")
        
        host, port, username, password, use_ssl = (
            mikrotik_config['host'], mikrotik_config['port'],
            mikrotik_config['username'], mikrotik_config['password'],
            mikrotik_config.get('use_ssl', False)
        )
        # Basic check for placeholder/default config before attempting connection
        if host == "192.168.88.1" and username == "admin" and password == "" and not os.path.exists(config_loader.config_file):
             logger.warning("get_mikrotik_api: Attempting to connect with default placeholder config and no config file saved yet. Connection will likely fail or use defaults.")
        
        logger.info(f"Attempting to connect to Mikrotik: {host}:{port} (SSL: {use_ssl})")
        try:
            g.mikrotik_connection = librouteros.connect(
                host=host, username=username, password=password, port=port, ssl=use_ssl
            )
            g.mikrotik_api = g.mikrotik_connection
            logger.info("Mikrotik connection established in get_mikrotik_api.")
        except (librouteros.exceptions.LibRouterosError, TrapError, socket.error, ConnectionRefusedError, OSError) as e: # More specific exceptions
            logger.error(f"Mikrotik connection failed in get_mikrotik_api: {e}")
            g.mikrotik_api = None # Ensure it's None if connection fails
        except Exception as e: # Catch any other unexpected error during connection
            logger.error(f"Unexpected error during Mikrotik connection in get_mikrotik_api: {e}")
            g.mikrotik_api = None # Ensure it's None
    else:
        logger.debug("get_mikrotik_api: Reusing existing Mikrotik API from 'g'.")
    
    api_to_return = g.get('mikrotik_api', None)
    logger.debug(f"get_mikrotik_api: Returning API object: {'Exists' if api_to_return else 'None'}")
    return api_to_return

@app.teardown_appcontext
def teardown_connection(exception):
    """Closes the Mikrotik connection after each request."""
    mikrotik_connection = g.pop('mikrotik_connection', None)
    if mikrotik_connection:
        mikrotik_connection.close()
        logger.info("Mikrotik connection closed.")


class RouterOSService:
    """Service class for all Mikrotik RouterOS interactions."""
    def __init__(self):
        pass # Connection is managed globally via get_mikrotik_api

    def test_connection(self) -> tuple[bool, str]:
        """Test connection to Mikrotik router."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Connection failed: Could not establish API session. Check config and router status."
            identity_records = list(api.path('system', 'identity').select('name'))

            router_name = 'Mikrotik Router'
            if identity_records:
                router_name = identity_records[0].get('name', 'Mikrotik Router')

            return True, f"Connected successfully to {router_name}"
        except ConnectionError as e:
            logger.error(f"Connection test failed: {e}")
            return False, f"Connection failed: {e}"
        except Exception as e:
            logger.error(f"Unexpected error during connection test: {str(e)}")
            return False, f"Unexpected error during connection test: {str(e)}"

    def get_hotspot_users(self) -> list:
        """Get all hotspot users."""
        try:
            api = get_mikrotik_api()
            if api is None:
                logger.error("Error getting users: Mikrotik API not available.")
                return []
            users = list(api.path('ip', 'hotspot', 'user').select(
                '.id', 'name', 'password', 'profile', 'disabled', 'limit-uptime', 'limit-bytes-total',
                'uptime', 'bytes-in', 'bytes-out', 'comment', 'limit-bytes-in', 'limit-bytes-out'
            ))
            return users
        except Exception as e:
            logger.error(f"Error getting users: {str(e)}")
            return []

    def create_hotspot_user(self, user_data: dict) -> tuple[bool, str]:
        """Create new hotspot user."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            # Clean up potential None values before sending to router
            valid_user_data = {k: v for k, v in user_data.items() if v is not None}
            api.path('ip', 'hotspot', 'user').add(**valid_user_data)
            
            # Auto-record revenue
            if REVENUE_TRACKING_ENABLED:
                try:
                    username = user_data.get('name', 'unknown')
                    profile = user_data.get('profile', 'default')
                    revenue_service.record_sale(
                        username=username,
                        profile=profile,
                        quantity=1,
                        payment_method='cash',
                        notes='Single user creation'
                    )
                    logger.info(f"Revenue recorded for user: {username}")
                except Exception as rev_error:
                    logger.warning(f"Failed to record revenue: {rev_error}")
            
            return True, "User created successfully"
        except (TrapError, Exception) as e:
            logger.error(f"Error creating user: {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"

    def edit_hotspot_user(self, username: str, new_data: dict) -> tuple[bool, str]:
        """Edit existing hotspot user."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            users = list(api.path('ip', 'hotspot', 'user').select('.id').where(name=username))
            if not users:
                return False, "User not found"
            
            user_id = users[0]['.id']
            api.path('ip', 'hotspot', 'user').set(**new_data, **{'.id': user_id})
            return True, "User updated successfully"
        except (TrapError, Exception) as e:
            logger.error(f"Error editing user '{username}': {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"

    def delete_hotspot_user(self, username: str) -> tuple[bool, str]:
        """Delete hotspot user."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            users = list(api.path('ip', 'hotspot', 'user').select('.id').where(name=username))
            if not users:
                return False, "User not found"

            user_id = users[0]['.id']
            api.path('ip', 'hotspot', 'user').remove(user_id)
            return True, "User deleted successfully"
        except (TrapError, Exception) as e:
            logger.error(f"Error deleting user '{username}': {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"
    
    def get_active_sessions(self) -> list:
        """Get active hotspot sessions."""
        try:
            api = get_mikrotik_api()
            if api is None:
                logger.error("Error getting active sessions: Mikrotik API not available.")
                return []
            sessions = list(api.path('ip', 'hotspot', 'active').select(
                'user', 'address', 'mac-address', 'uptime', 'bytes-in', 'bytes-out',
                'session-time-left', 'idle-time', '.id'
            ))
            return sessions
        except Exception as e:
            logger.error(f"Error getting active sessions: {str(e)}")
            return []

    def disconnect_user(self, active_id: str) -> tuple[bool, str]:
        """Disconnect active user session by its .id."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            api.path('ip', 'hotspot', 'active').remove(active_id)
            return True, "User disconnected successfully"
        except (TrapError, Exception) as e:
            logger.error(f"Error disconnecting user: {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"

    def get_user_profiles(self) -> list:
        """Get hotspot user profiles."""
        try:
            api = get_mikrotik_api()
            if api is None:
                logger.error("Error getting profiles: Mikrotik API not available.")
                return []
            profiles = list(api.path('ip', 'hotspot', 'user', 'profile').select(
                '.id', 'name', 'rate-limit', 'session-timeout', 'shared-users',
                'mac-cookie-timeout', 'keepalive-timeout'
            ))
            return profiles
        except Exception as e:
            logger.error(f"Error getting profiles: {str(e)}")
            return []
    
    def create_hotspot_profile(self, profile_data: dict) -> tuple[bool, str]:
        """Creates a new hotspot user profile."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            data_to_add = {k: v for k, v in profile_data.items() if v}
            api.path('ip', 'hotspot', 'user', 'profile').add(**data_to_add)
            return True, f"Profile '{profile_data['name']}' created successfully."
        except (TrapError, Exception) as e:
            logger.error(f"Error creating profile: {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"

    def edit_hotspot_profile(self, profile_id: str, new_data: dict) -> tuple[bool, str]:
        """Edits an existing hotspot user profile."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            api.path('ip', 'hotspot', 'user', 'profile').set(**new_data, **{'.id': profile_id})
            return True, "Profile updated successfully."
        except (TrapError, Exception) as e:
            logger.error(f"Error editing profile: {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"

    def delete_hotspot_profile(self, profile_id: str) -> tuple[bool, str]:
        """Deletes a hotspot user profile."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available"
            api.path('ip', 'hotspot', 'user', 'profile').remove(profile_id)
            return True, "Profile deleted successfully."
        except (TrapError, Exception) as e:
            logger.error(f"Error deleting profile: {str(e)}")
            return False, f"Mikrotik Error: {str(e)}"
    
    def _parse_ros_time(self, time_str: str) -> int:
        """Parses RouterOS time string (e.g., 1w2d3h4m5s) into seconds."""
        if not time_str:
            return 0
        total_seconds = 0
        matches = re.findall(r'(\d+)([wdhms])', time_str)
        for value, unit in matches:
            value = int(value)
            if unit == 'w': total_seconds += value * 604800
            elif unit == 'd': total_seconds += value * 86400
            elif unit == 'h': total_seconds += value * 3600
            elif unit == 'm': total_seconds += value * 60
            elif unit == 's': total_seconds += value
        return total_seconds
    
    def get_expiring_users(self, days_ahead: int = 7) -> list:
        """Get users that will expire within specified days."""
        try:
            api = get_mikrotik_api()
            if api is None:
                logger.error("Error getting expiring users: Mikrotik API not available.")
                return []
            
            users = list(api.path('ip', 'hotspot', 'user').select(
                '.id', 'name', 'password', 'profile', 'disabled', 'limit-uptime', 
                'uptime', 'comment'
            ))
            
            expiring_users = []
            current_time = time.time()
            
            for user in users:
                if user.get('disabled') == 'true':
                    continue
                    
                limit_uptime = user.get('limit-uptime', '')
                uptime = user.get('uptime', '')
                
                if limit_uptime and uptime:
                    limit_seconds = self._parse_ros_time(limit_uptime)
                    used_seconds = self._parse_ros_time(uptime)
                    remaining_seconds = limit_seconds - used_seconds
                    
                    if remaining_seconds > 0 and remaining_seconds <= (days_ahead * 86400):
                        expiring_users.append({
                            'username': user.get('name'),
                            'profile': user.get('profile'),
                            'remaining_time': remaining_seconds,
                            'remaining_days': round(remaining_seconds / 86400, 1),
                            'limit_uptime': limit_uptime,
                            'uptime': uptime
                        })
            
            return expiring_users
            
        except Exception as e:
            logger.error(f"Error getting expiring users: {str(e)}")
            return []
    
    def cleanup_expired_users(self) -> tuple[bool, str, int]:
        """Automatically cleanup users that have exceeded their time limits."""
        try:
            api = get_mikrotik_api()
            if api is None:
                return False, "Mikrotik connection not available", 0
            
            users = list(api.path('ip', 'hotspot', 'user').select(
                '.id', 'name', 'limit-uptime', 'uptime', 'disabled'
            ))
            
            expired_users = []
            
            for user in users:
                if user.get('disabled') == 'true':
                    continue
                    
                limit_uptime = user.get('limit-uptime', '')
                uptime = user.get('uptime', '')
                
                if limit_uptime and uptime:
                    limit_seconds = self._parse_ros_time(limit_uptime)
                    used_seconds = self._parse_ros_time(uptime)
                    
                    if used_seconds >= limit_seconds:
                        expired_users.append(user)
            
            # Disable expired users instead of deleting them
            disabled_count = 0
            for user in expired_users:
                try:
                    api.path('ip', 'hotspot', 'user').set(**{'disabled': 'true', '.id': user['.id']})
                    disabled_count += 1
                    logger.info(f"Disabled expired user: {user.get('name')}")
                except Exception as e:
                    logger.error(f"Failed to disable expired user {user.get('name')}: {e}")
            
            return True, f"Successfully disabled {disabled_count} expired users", disabled_count
            
        except Exception as e:
            logger.error(f"Error during expired users cleanup: {str(e)}")
            return False, f"Cleanup failed: {str(e)}", 0

    def find_and_delete_expired_users(self) -> tuple[bool, str, int]:
        """Finds and deletes users who have exceeded their time or data limits."""
        try:
            api = get_mikrotik_api()
            if api is None: # Check if API connection failed initially
                return False, "Mikrotik connection not available", 0
            
            users = self.get_hotspot_users() 
            # get_hotspot_users itself will return [] if api was None, so this is safe.
            # However, if api was None for this call but not for the initial api check,
            # we might want to re-check. But the current pattern is one api per request.
            if not users and api is None: # If users list is empty because api became None
                 return False, "Mikrotik connection not available (users fetch failed)", 0

            deleted_count = 0
            errors = []

            for user in users:
                is_expired = False
                # Check time limit
                if user.get('limit-uptime') and user['limit-uptime'] != '0s':
                    limit_sec = self._parse_ros_time(user['limit-uptime'])
                    usage_sec = self._parse_ros_time(user.get('uptime', '0s'))
                    if limit_sec > 0 and usage_sec >= limit_sec:
                        is_expired = True

                # Check total data limit
                if not is_expired and user.get('limit-bytes-total') and int(user['limit-bytes-total']) > 0:
                    limit_bytes = int(user['limit-bytes-total'])
                    usage_bytes = int(user.get('bytes-in', 0)) + int(user.get('bytes-out', 0))
                    if usage_bytes >= limit_bytes:
                        is_expired = True
                
                if is_expired:
                    try:
                        api.path('ip', 'hotspot', 'user').remove(user['.id'])
                        deleted_count += 1
                        logger.info(f"Deleted expired user '{user['name']}'")
                    except Exception as e:
                        errors.append(user['name'])
                        logger.error(f"Failed to delete expired user '{user['name']}': {e}")
            
            message = f"Successfully deleted {deleted_count} expired user(s)."
            if errors:
                message += f" Failed to delete: {', '.join(errors)}."
            
            return True, message, deleted_count
        except Exception as e:
            logger.error(f"Error during expired user cleanup: {str(e)}")
            return False, f"An unexpected error occurred: {str(e)}", 0

    def get_basic_bandwidth_analytics(self) -> dict:
        """Calculates basic bandwidth analytics from hotspot user data."""
        users = self.get_hotspot_users() # This already handles API non-availability by returning []
        
        default_analytics = {
            'total_data_all_users': 0,
            'all_users_sorted_by_data': [],
            'data_usage_by_profile': {}
        }

        if not users: # Covers API failure or no users
            return default_analytics

        total_data_all_users = 0
        users_with_total_data = []
        data_by_profile = {}

        for user in users:
            try:
                # Ensure bytes are treated as numbers, default to 0 if not present or not convertible
                bytes_in = int(user.get('bytes-in', 0) or 0)
                bytes_out = int(user.get('bytes-out', 0) or 0)
            except ValueError: # Handle case where byte counts are not valid integers
                logger.warning(f"User '{user.get('name', 'Unknown')}' has invalid byte count, treating as 0.")
                bytes_in = 0
                bytes_out = 0
                
            user_total_data = bytes_in + bytes_out
            total_data_all_users += user_total_data

            users_with_total_data.append({
                'name': user.get('name'),
                'profile': user.get('profile'),
                'bytes_in': bytes_in,
                'bytes_out': bytes_out,
                'total_data': user_total_data,
                'comment': user.get('comment') 
            })

            profile_name = user.get('profile', 'N/A')
            data_by_profile[profile_name] = data_by_profile.get(profile_name, 0) + user_total_data
            
        sorted_users = sorted(users_with_total_data, key=lambda u: u['total_data'], reverse=True)

        return {
            'total_data_all_users': total_data_all_users,
            'all_users_sorted_by_data': sorted_users,
            'data_usage_by_profile': data_by_profile
        }

    def delete_users_by_profile(self, profile_name: str) -> tuple[bool, str, int]:
        """Deletes hotspot users belonging to a specific profile."""
        api = get_mikrotik_api()
        if api is None:
            return False, "Mikrotik connection not available", 0

        users = self.get_hotspot_users()
        if not users and get_mikrotik_api() is None: # Re-check API status if user list is empty
            return False, "Mikrotik connection not available (users fetch failed)", 0

        deleted_count = 0
        failed_count = 0
        users_to_delete_ids = []

        for user in users:
            if user.get('profile') == profile_name:
                users_to_delete_ids.append(user['.id'])

        if not users_to_delete_ids:
            return True, f"No users found for profile '{profile_name}'. Nothing to delete.", 0

        for user_id in users_to_delete_ids:
            try:
                api.path('ip', 'hotspot', 'user').remove(user_id)
                deleted_count += 1
            except (TrapError, Exception) as e:
                logger.error(f"Failed to delete user with ID '{user_id}' from profile '{profile_name}': {e}")
                failed_count += 1
        
        message = f"Successfully deleted {deleted_count} user(s) from profile '{profile_name}'."
        if failed_count > 0:
            message += f" Failed to delete {failed_count} user(s)."
        
        return True, message, deleted_count

    def delete_users_by_active_status(self, is_disabled: bool) -> tuple[bool, str, int]:
        """Deletes hotspot users based on their active (enabled/disabled) status."""
        api = get_mikrotik_api()
        if api is None:
            return False, "Mikrotik connection not available", 0

        users = self.get_hotspot_users()
        if not users and get_mikrotik_api() is None: # Re-check API status if user list is empty
            return False, "Mikrotik connection not available (users fetch failed)", 0

        deleted_count = 0
        failed_count = 0
        target_status_str = 'true' if is_disabled else 'false'
        users_to_delete_ids = []

        for user in users:
            if user.get('disabled') == target_status_str:
                users_to_delete_ids.append(user['.id'])
        
        status_desc = "disabled" if is_disabled else "active (enabled)"
        if not users_to_delete_ids:
            return True, f"No {status_desc} users found. Nothing to delete.", 0

        for user_id in users_to_delete_ids:
            try:
                api.path('ip', 'hotspot', 'user').remove(user_id)
                deleted_count += 1
            except (TrapError, Exception) as e:
                logger.error(f"Failed to delete user with ID '{user_id}' (status: {status_desc}): {e}")
                failed_count += 1
        
        message = f"Successfully deleted {deleted_count} {status_desc} user(s)."
        if failed_count > 0:
            message += f" Failed to delete {failed_count} user(s)."
            
        return True, message, deleted_count

router_os_service = RouterOSService()

# --- Helper Functions ---
def format_bytes_for_export(bytes_val):
    if not bytes_val or bytes_val == '0' or bytes_val == '': return "Unlimited"
    try:
        numeric_bytes = float(bytes_val)
        if numeric_bytes == 0: return "Unlimited"
        k = 1024
        sizes = ['B', 'KB', 'MB', 'GB', 'TB']
        if numeric_bytes < 1: return f"{numeric_bytes:.0f} B"
        i = min(len(sizes) - 1, int(math.floor(math.log(numeric_bytes) / math.log(k))))
        return f"{numeric_bytes / math.pow(k, i):.2f} {sizes[i]}"
    except (ValueError, TypeError):
        return str(bytes_val)

def generate_qr_code_base64(login_url, username, password, box_size=6, border=1):
    """Generates a QR code for login and returns a Base64 encoded string."""
    if not QRCODE_AVAILABLE: return None
    
    full_url = f"{login_url}?username={username}&password={password}"
    qr = qrcode.QRCode(version=1, box_size=box_size, border=border, error_correction=qrcode.constants.ERROR_CORRECT_L)
    qr.add_data(full_url)
    qr.make(fit=True)
    
    img = qr.make_image(image_factory=StyledPilImage, module_drawer=RoundedModuleDrawer())
    
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

# --- Flask Routes ---
@app.route('/')
def login_page():
    """Serves the login page."""
    return send_from_directory(get_base_path(), 'login.html')

@app.route('/dashboard')
def index():
    """Serves the main dashboard page."""
    # TODO: Add authentication check here in a later step
    return send_from_directory(get_base_path(), 'mikrotik_userman_dashboard.html')

@app.route('/api/initial-connect', methods=['POST'])
def initial_connect():
    global app_config # Ensure we're updating the global app_config
    data = request.json
    host = data.get('host')
    port = data.get('port')
    username = data.get('username')
    password = data.get('password') # Password can be empty

    if not all([host, port is not None, username is not None]): # port can be 0, username can be empty string
        return jsonify({'success': False, 'message': 'Host, Port, and Username are required.'}), 400

    try:
        port = int(port)
        if not (0 <= port <= 65535): # Port 0 is technically valid for OS to pick one
            raise ValueError("Invalid port number")
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid port number. Must be between 0 and 65535.'}), 400

    logger.info(f"Attempting initial connection to Mikrotik: {host}:{port} with user: {username}")
    try:
        # Attempt connection
        temp_conn = librouteros.connect(
            host=host,
            username=username,
            password=password,
            port=port,
            ssl=app_config['mikrotik'].get('use_ssl', False) # Use current SSL setting or default
        )
        temp_conn.close() # Close if successful, we just tested it.
        logger.info("Initial connection test successful.")

        # Update config.json
        new_mikrotik_config = {
            "host": host,
            "port": port,
            "username": username,
            "password": password, # Save the password
            "use_ssl": app_config['mikrotik'].get('use_ssl', False), # Preserve existing SSL setting
            "hotspot_login_url": app_config['mikrotik'].get('hotspot_login_url', '') # Preserve existing
        }
        config_loader.update_config({'mikrotik': new_mikrotik_config})
        app_config = config_loader.get_config() # Reload app_config to reflect changes

        return jsonify({'success': True, 'message': 'Successfully connected and configuration saved.'})

    except (librouteros.exceptions.LibRouterosError, TrapError, socket.error, ConnectionRefusedError, OSError) as e:
        logger.error(f"Initial connection failed: {e}")
        # Sanitize error message for user
        error_message = str(e)
        if "authentication failed" in error_message.lower():
            return jsonify({'success': False, 'message': 'Authentication failed. Please check username and password.'}), 401
        elif "connection refused" in error_message.lower() or "timed out" in error_message.lower() or "no route to host" in error_message.lower():
            return jsonify({'success': False, 'message': 'Connection refused or timed out. Check IP address, port, and router firewall.'}), 400
        return jsonify({'success': False, 'message': f'Connection failed: {e}.'}), 400
    except Exception as e:
        logger.error(f"Unexpected error during initial connection: {e}")
        return jsonify({'success': False, 'message': f'An unexpected error occurred: {e}.'}), 500


@app.route('/api/test-connection', methods=['POST'])
def test_connection():
    success, message = router_os_service.test_connection()
    return jsonify({'success': success, 'message': message})

@app.route('/api/config', methods=['GET'])
def get_config_route():
    cfg = config_loader.get_config()
    # Add status of optional features
    cfg['features'] = {
        'pdf_export': WEASYPRINT_AVAILABLE,
        'qr_codes': QRCODE_AVAILABLE
    }
    return jsonify(cfg)

@app.route('/api/config', methods=['POST'])
def update_config_route():
    data = request.json
    config_loader.update_config(data)
    return jsonify({'success': True, 'message': 'Configuration updated and saved.'})

# Old dashboard stats route removed - now using enhanced version at /api/dashboard/stats

@app.route('/api/users', methods=['GET'])
def get_users():
    users = router_os_service.get_hotspot_users()
    return jsonify({'users': users})

@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.json
    username = data.get('name')
    password = data.get('password')
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required.'}), 400
    
    success, message = router_os_service.create_hotspot_user(data)
    return jsonify({'success': success, 'message': message})
    
@app.route('/api/bulk-create-users', methods=['POST'])
def bulk_create_users():
    data = request.json
    number_of_users = data.get('number_of_users')
    profile = data.get('profile')
    username_length = int(data.get('username_length', 6))
    password_length = int(data.get('password_length', 8))
    
    # New parameters for voucher generation
    username_prefix = data.get('username_prefix', '')
    username_charset_key = data.get('username_charset', 'alphanumeric')
    password_charset_key = data.get('password_charset', 'alphanumeric_symbols')
    comment_for_batch = data.get('comment_prefix', '') # This is now the batch name/comment
    price = data.get('price', '0')  # Add price parameter

    if not all([number_of_users, profile]):
        return jsonify({'success': False, 'message': 'Number of users and profile are required.'}), 400
    if int(number_of_users) <= 0:
        return jsonify({'success': False, 'message': 'Number of users must be positive.'}), 400

    # Define character sets
    safe_symbols = '!@#$%^&*-=+' # Define a set of symbols considered safe for passwords
    charsets = {
        'alphanumeric': string.ascii_letters + string.digits,
        'alphanumeric_upper': string.ascii_uppercase + string.digits,
        'alphanumeric_lower': string.ascii_lowercase + string.digits,
        'numeric': string.digits,
        'alpha_upper': string.ascii_uppercase,
        'alpha_lower': string.ascii_lowercase,
        'alphanumeric_symbols': string.ascii_letters + string.digits + safe_symbols
    }

    username_chars = charsets.get(username_charset_key, charsets['alphanumeric'])
    password_chars = charsets.get(password_charset_key, charsets['alphanumeric_symbols'])

    # Base user data, excluding what's generated per user or specific to bulk operation
    # Ensure only valid Mikrotik parameters are passed by being more selective or cleaning later
    base_user_data_keys = ['profile', 'limit-uptime', 'limit-bytes-total', 'server'] # server is a common param for hotspot users
    base_user_data = {k: data[k] for k in base_user_data_keys if k in data and data[k]}


    created_credentials = []
    errors = []
    
    for _ in range(int(number_of_users)):
        random_username_part = ''.join(random.choices(username_chars, k=username_length))
        username = username_prefix + random_username_part
        password = ''.join(random.choices(password_chars, k=password_length))
        
        user_data = base_user_data.copy()
        user_data['name'] = username
        user_data['password'] = password
        
        # Build comment with price and batch info
        comment_parts = []
        if price and price != '0':
            comment_parts.append(f"PRICE:{price}")
        if comment_for_batch:
            comment_parts.append(comment_for_batch)
        
        if comment_parts:
            user_data['comment'] = '|'.join(comment_parts)

        success, msg = router_os_service.create_hotspot_user(user_data)
        if success:
            created_credentials.append({'username': username, 'password': password})
        else:
            errors.append({'username': username, 'error': msg})

    return jsonify({
        'success': len(errors) == 0,
        'message': f"Created {len(created_credentials)} users. Failed: {len(errors)}.",
        'created_credentials': created_credentials,
        'errors': errors
    })

@app.route('/api/users/<username>', methods=['PUT'])
def edit_user(username: str):
    data = request.json
    if 'disabled' in data:
        data['disabled'] = 'true' if data['disabled'] else 'false'

    success, message = router_os_service.edit_hotspot_user(username, data)
    return jsonify({'success': success, 'message': message})

@app.route('/api/users/<username>', methods=['DELETE'])
def delete_user(username: str):
    success, message = router_os_service.delete_hotspot_user(username)
    return jsonify({'success': success, 'message': message})

@app.route('/api/active-sessions', methods=['GET'])
def get_active_sessions_route():
    sessions = router_os_service.get_active_sessions()
    return jsonify({'sessions': sessions})

@app.route('/api/disconnect-user/<active_id>', methods=['POST'])
def disconnect_user_session(active_id: str):
    success, message = router_os_service.disconnect_user(active_id)
    return jsonify({'success': success, 'message': message})

@app.route('/api/revenue/track-activations', methods=['POST'])
def track_revenue_on_activations():
    """Track revenue for newly activated users"""
    if not REVENUE_TRACKING_ENABLED:
        return jsonify({'success': False, 'message': 'Revenue tracking not enabled'}), 400
    
    try:
        # Get active sessions
        sessions = router_os_service.get_active_sessions()
        # Get all users
        users = router_os_service.get_hotspot_users()
        
        tracked_count = 0
        revenue_total = 0
        
        # Check each active session
        for session in sessions:
            username = session.get('user', '')
            
            # Find the user details
            user = next((u for u in users if u.get('name') == username), None)
            if not user:
                continue
            
            # Check if user has price in comment
            comment = user.get('comment', '')
            if comment and comment.startswith('PRICE:'):
                try:
                    price_str = comment.replace('PRICE:', '').strip()
                    price = float(price_str)
                    
                    # Check if revenue already recorded for this user
                    # (You can add a flag in comment like "PRICE:500|RECORDED" to avoid double counting)
                    if '|RECORDED' not in comment:
                        # Record revenue
                        revenue_service.record_sale(
                            username=username,
                            profile=user.get('profile', 'N/A'),
                            quantity=1,
                            payment_method='activation',
                            notes=f'Auto-recorded on activation'
                        )
                        
                        # Update comment to mark as recorded
                        api = get_mikrotik_api()
                        if api:
                            try:
                                api.path('ip', 'hotspot', 'user').update(
                                    **{'.id': user.get('.id'), 'comment': f"{comment}|RECORDED"}
                                )
                            finally:
                                api.close()
                        
                        tracked_count += 1
                        revenue_total += price
                        logger.info(f"Recorded revenue for activated user: {username}, price: {price}")
                        
                except (ValueError, Exception) as e:
                    logger.error(f"Error processing revenue for {username}: {e}")
                    continue
        
        return jsonify({
            'success': True,
            'tracked_count': tracked_count,
            'revenue_total': revenue_total,
            'message': f'Tracked {tracked_count} activations, total revenue: {revenue_total}'
        })
        
    except Exception as e:
        logger.error(f"Error tracking activations: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/delete-expired-users', methods=['POST'])
def delete_expired_users_route():
    success, message, count = router_os_service.find_and_delete_expired_users()
    return jsonify({'success': success, 'message': message, 'deleted_count': count})

@app.route('/api/users/delete-by-profile/<profile_name>', methods=['DELETE'])
def delete_users_by_profile_route(profile_name: str):
    """Route to delete users based on their profile name."""
    try:
        success, message, deleted_count = router_os_service.delete_users_by_profile(profile_name)
        return jsonify({'success': success, 'message': message, 'deleted_count': deleted_count})
    except Exception as e:
        logger.error(f"Error in delete_users_by_profile_route for profile '{profile_name}': {str(e)}")
        # It's good practice to translate error messages for the user
        user_message = _("An unexpected error occurred while deleting users by profile.")
        return jsonify({'success': False, 'message': user_message, 'deleted_count': 0}), 500

@app.route('/api/users/delete-by-active-status/<status>', methods=['DELETE'])
def delete_users_by_active_status_route(status: str):
    """Route to delete users based on their active/disabled status."""
    is_disabled: bool
    if status.lower() == 'disabled':
        is_disabled = True
    elif status.lower() == 'active':
        is_disabled = False
    else:
        return jsonify({
            'success': False, 
            'message': 'Invalid status parameter. Must be "active" or "disabled".',
            'deleted_count': 0
        }), 400
    
    try:
        success, message, deleted_count = router_os_service.delete_users_by_active_status(is_disabled)
        return jsonify({'success': success, 'message': message, 'deleted_count': deleted_count})
    except Exception as e:
        # Determine status description for logging based on the validated input
        status_desc = "disabled" if is_disabled else "active"
        logger.error(f"Error in delete_users_by_active_status_route for {status_desc} users: {str(e)}")
        user_message = _("An unexpected error occurred while deleting users by status.")
        return jsonify({'success': False, 'message': user_message, 'deleted_count': 0}), 500

# --- BULK USER OPERATIONS ---
@app.route('/api/users/bulk-enable', methods=['POST'])
def bulk_enable_users():
    """Enable multiple users at once."""
    try:
        data = request.json
        usernames = data.get('usernames', [])
        
        if not usernames:
            return jsonify({'success': False, 'message': _('No users specified for bulk enable operation.')}), 400
        
        success_count = 0
        failed_users = []
        
        for username in usernames:
            success, message = router_os_service.edit_hotspot_user(username, {'disabled': 'false'})
            if success:
                success_count += 1
            else:
                failed_users.append(username)
        
        if success_count == len(usernames):
            return jsonify({
                'success': True, 
                'message': _('Successfully enabled {0} users.').format(success_count),
                'enabled_count': success_count
            })
        else:
            return jsonify({
                'success': True, 
                'message': _('Enabled {0} users. Failed to enable {1} users.').format(success_count, len(failed_users)),
                'enabled_count': success_count,
                'failed_users': failed_users
            })
            
    except Exception as e:
        logger.error(f"Error in bulk_enable_users: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred during bulk enable operation.')}), 500

@app.route('/api/users/bulk-disable', methods=['POST'])
def bulk_disable_users():
    """Disable multiple users at once."""
    try:
        data = request.json
        usernames = data.get('usernames', [])
        
        if not usernames:
            return jsonify({'success': False, 'message': _('No users specified for bulk disable operation.')}), 400
        
        success_count = 0
        failed_users = []
        
        for username in usernames:
            success, message = router_os_service.edit_hotspot_user(username, {'disabled': 'true'})
            if success:
                success_count += 1
            else:
                failed_users.append(username)
        
        if success_count == len(usernames):
            return jsonify({
                'success': True, 
                'message': _('Successfully disabled {0} users.').format(success_count),
                'disabled_count': success_count
            })
        else:
            return jsonify({
                'success': True, 
                'message': _('Disabled {0} users. Failed to disable {1} users.').format(success_count, len(failed_users)),
                'disabled_count': success_count,
                'failed_users': failed_users
            })
            
    except Exception as e:
        logger.error(f"Error in bulk_disable_users: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred during bulk disable operation.')}), 500

@app.route('/api/users/bulk-delete', methods=['POST'])
def bulk_delete_users():
    """Delete multiple users at once."""
    try:
        data = request.json
        usernames = data.get('usernames', [])
        
        if not usernames:
            return jsonify({'success': False, 'message': _('No users specified for bulk delete operation.')}), 400
        
        success_count = 0
        failed_users = []
        
        for username in usernames:
            success, message = router_os_service.delete_hotspot_user(username)
            if success:
                success_count += 1
            else:
                failed_users.append(username)
        
        if success_count == len(usernames):
            return jsonify({
                'success': True, 
                'message': _('Successfully deleted {0} users.').format(success_count),
                'deleted_count': success_count
            })
        else:
            return jsonify({
                'success': True, 
                'message': _('Deleted {0} users. Failed to delete {1} users.').format(success_count, len(failed_users)),
                'deleted_count': success_count,
                'failed_users': failed_users
            })
            
    except Exception as e:
        logger.error(f"Error in bulk_delete_users: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred during bulk delete operation.')}), 500

# --- USER EXPIRATION MANAGEMENT ---
@app.route('/api/users/expiring', methods=['GET'])
def get_expiring_users():
    """Get users that will expire soon."""
    try:
        days_ahead = int(request.args.get('days', 7))
        expiring_users = router_os_service.get_expiring_users(days_ahead)
        
        return jsonify({
            'success': True,
            'expiring_users': expiring_users,
            'count': len(expiring_users),
            'days_ahead': days_ahead
        })
        
    except Exception as e:
        logger.error(f"Error getting expiring users: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching expiring users.')}), 500

@app.route('/api/users/cleanup-expired', methods=['POST'])
def cleanup_expired_users():
    """Cleanup expired users by disabling them."""
    try:
        success, message, count = router_os_service.cleanup_expired_users()
        
        return jsonify({
            'success': success,
            'message': message,
            'disabled_count': count
        })
        
    except Exception as e:
        logger.error(f"Error during expired users cleanup: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred during expired users cleanup.')}), 500

# --- USER STATISTICS AND REPORTS ---
@app.route('/api/reports/user-statistics', methods=['GET'])
def get_user_statistics():
    """Get comprehensive user statistics and usage reports."""
    try:
        users = router_os_service.get_hotspot_users()
        active_sessions = router_os_service.get_active_sessions()
        
        # Basic statistics
        total_users = len(users)
        active_users = len([u for u in users if u.get('disabled') != 'true'])
        disabled_users = total_users - active_users
        current_sessions = len(active_sessions)
        
        # Profile statistics
        profile_stats = {}
        for user in users:
            profile = user.get('profile', 'No Profile')
            if profile not in profile_stats:
                profile_stats[profile] = {'total': 0, 'active': 0, 'disabled': 0}
            profile_stats[profile]['total'] += 1
            if user.get('disabled') == 'true':
                profile_stats[profile]['disabled'] += 1
            else:
                profile_stats[profile]['active'] += 1
        
        # Usage statistics
        total_bytes_in = 0
        total_bytes_out = 0
        users_with_usage = 0
        
        for user in users:
            bytes_in = user.get('bytes-in', '0')
            bytes_out = user.get('bytes-out', '0')
            
            if bytes_in and bytes_in != '0':
                total_bytes_in += int(bytes_in)
                users_with_usage += 1
            if bytes_out and bytes_out != '0':
                total_bytes_out += int(bytes_out)
        
        # Time-based statistics
        users_with_time_limits = len([u for u in users if u.get('limit-uptime')])
        users_with_data_limits = len([u for u in users if u.get('limit-bytes-total')])
        
        return jsonify({
            'success': True,
            'statistics': {
                'users': {
                    'total': total_users,
                    'active': active_users,
                    'disabled': disabled_users,
                    'current_sessions': current_sessions,
                    'with_time_limits': users_with_time_limits,
                    'with_data_limits': users_with_data_limits,
                    'with_usage': users_with_usage
                },
                'profiles': profile_stats,
                'usage': {
                    'total_bytes_in': total_bytes_in,
                    'total_bytes_out': total_bytes_out,
                    'total_bytes': total_bytes_in + total_bytes_out,
                    'total_gb': round((total_bytes_in + total_bytes_out) / (1024**3), 2)
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting user statistics: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching user statistics.')}), 500

@app.route('/api/reports/usage-summary', methods=['GET'])
def get_usage_summary():
    """Get detailed usage summary for all users."""
    try:
        users = router_os_service.get_hotspot_users()
        
        usage_data = []
        for user in users:
            username = user.get('name', 'Unknown')
            profile = user.get('profile', 'No Profile')
            disabled = user.get('disabled', 'false') == 'true'
            
            # Parse usage data
            bytes_in = int(user.get('bytes-in', '0') or '0')
            bytes_out = int(user.get('bytes-out', '0') or '0')
            total_bytes = bytes_in + bytes_out
            
            # Parse time data
            uptime = user.get('uptime', '0s')
            limit_uptime = user.get('limit-uptime', '')
            limit_bytes = user.get('limit-bytes-total', '')
            
            usage_data.append({
                'username': username,
                'profile': profile,
                'disabled': disabled,
                'bytes_in': bytes_in,
                'bytes_out': bytes_out,
                'total_bytes': total_bytes,
                'total_mb': round(total_bytes / (1024**2), 2),
                'uptime': uptime,
                'limit_uptime': limit_uptime,
                'limit_bytes': limit_bytes,
                'comment': user.get('comment', '')
            })
        
        # Sort by total usage
        usage_data.sort(key=lambda x: x['total_bytes'], reverse=True)
        
        return jsonify({
            'success': True,
            'usage_data': usage_data,
            'total_users': len(usage_data)
        })
        
    except Exception as e:
        logger.error(f"Error getting usage summary: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching usage summary.')}), 500

# --- BACKUP AND RESTORE FUNCTIONALITY ---
@app.route('/api/backup/create', methods=['POST'])
def create_backup():
    """Create a complete backup of all users and profiles."""
    try:
        # Get all users and profiles
        users = router_os_service.get_hotspot_users()
        profiles = router_os_service.get_user_profiles()
        
        # Create backup data structure
        backup_data = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'version': '2.0',
            'users': users,
            'profiles': profiles,
            'total_users': len(users),
            'total_profiles': len(profiles)
        }
        
        # Generate filename with timestamp
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        filename = f"mikrotik_backup_{timestamp}.json"
        
        return Response(
            json.dumps(backup_data, indent=2),
            mimetype="application/json",
            headers={"Content-disposition": f"attachment; filename={filename}"}
        )
        
    except Exception as e:
        logger.error(f"Error creating backup: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while creating backup.')}), 500

@app.route('/api/backup/restore', methods=['POST'])
def restore_backup():
    """Restore users and profiles from backup file."""
    try:
        if 'backup_file' not in request.files:
            return jsonify({'success': False, 'message': _('No backup file provided.')}), 400
        
        backup_file = request.files['backup_file']
        if backup_file.filename == '':
            return jsonify({'success': False, 'message': _('No backup file selected.')}), 400
        
        # Read and parse backup file
        backup_content = backup_file.read().decode('utf-8')
        backup_data = json.loads(backup_content)
        
        # Validate backup format
        if 'users' not in backup_data or 'profiles' not in backup_data:
            return jsonify({'success': False, 'message': _('Invalid backup file format.')}), 400
        
        users_to_restore = backup_data['users']
        profiles_to_restore = backup_data['profiles']
        
        # Restore profiles first
        profiles_created = 0
        profiles_failed = 0
        
        for profile in profiles_to_restore:
            profile_data = {
                'name': profile.get('name'),
                'rate-limit': profile.get('rate-limit', ''),
                'session-timeout': profile.get('session-timeout', ''),
                'shared-users': profile.get('shared-users', '1'),
                'mac-cookie-timeout': profile.get('mac-cookie-timeout', '3d'),
                'keepalive-timeout': profile.get('keepalive-timeout', '2m')
            }
            
            # Remove None values and .id
            profile_data = {k: v for k, v in profile_data.items() if v is not None and k != '.id'}
            
            success, message = router_os_service.create_hotspot_profile(profile_data)
            if success:
                profiles_created += 1
            else:
                profiles_failed += 1
                logger.warning(f"Failed to restore profile {profile.get('name')}: {message}")
        
        # Restore users
        users_created = 0
        users_failed = 0
        
        for user in users_to_restore:
            user_data = {
                'name': user.get('name'),
                'password': user.get('password'),
                'profile': user.get('profile', 'default'),
                'disabled': user.get('disabled', 'false'),
                'limit-uptime': user.get('limit-uptime', ''),
                'limit-bytes-total': user.get('limit-bytes-total', ''),
                'comment': user.get('comment', '')
            }
            
            # Remove None values and .id
            user_data = {k: v for k, v in user_data.items() if v is not None and k != '.id'}
            
            success, message = router_os_service.create_hotspot_user(user_data)
            if success:
                users_created += 1
            else:
                users_failed += 1
                logger.warning(f"Failed to restore user {user.get('name')}: {message}")
        
        return jsonify({
            'success': True,
            'message': _('Backup restored successfully.'),
            'profiles_created': profiles_created,
            'profiles_failed': profiles_failed,
            'users_created': users_created,
            'users_failed': users_failed,
            'backup_timestamp': backup_data.get('timestamp', 'Unknown')
        })
        
    except json.JSONDecodeError:
        return jsonify({'success': False, 'message': _('Invalid JSON format in backup file.')}), 400
    except Exception as e:
        logger.error(f"Error restoring backup: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while restoring backup.')}), 500

# --- SCHEDULED TASKS AND NOTIFICATIONS ---
@app.route('/api/tasks/schedule-cleanup', methods=['POST'])
def schedule_cleanup_task():
    """Schedule automatic cleanup of expired users."""
    try:
        data = request.json
        enabled = data.get('enabled', False)
        interval_hours = int(data.get('interval_hours', 24))
        
        # For now, we'll just return the configuration
        # In a full implementation, this would integrate with a task scheduler
        task_config = {
            'task_type': 'cleanup_expired',
            'enabled': enabled,
            'interval_hours': interval_hours,
            'next_run': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() + interval_hours * 3600))
        }
        
        # Save task configuration (in a real implementation, this would be persistent)
        logger.info(f"Cleanup task configured: {task_config}")
        
        return jsonify({
            'success': True,
            'message': _('Cleanup task scheduled successfully.'),
            'task_config': task_config
        })
        
    except Exception as e:
        logger.error(f"Error scheduling cleanup task: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while scheduling task.')}), 500

@app.route('/api/notifications/send-expiry-alert', methods=['POST'])
def send_expiry_notification():
    """Send notification about expiring users."""
    try:
        data = request.json
        email = data.get('email', '')
        days_ahead = int(data.get('days_ahead', 7))
        
        if not email:
            return jsonify({'success': False, 'message': _('Email address is required.')}), 400
        
        # Get expiring users
        expiring_users = router_os_service.get_expiring_users(days_ahead)
        
        if not expiring_users:
            return jsonify({
                'success': True,
                'message': _('No users expiring in the next {0} days.').format(days_ahead),
                'expiring_count': 0
            })
        
        # In a full implementation, this would send an actual email
        # For now, we'll just log the notification
        notification_content = {
            'to': email,
            'subject': f'Hotspot Users Expiring Soon - {len(expiring_users)} users',
            'expiring_users': expiring_users[:10],  # Limit to first 10 for email
            'total_expiring': len(expiring_users),
            'days_ahead': days_ahead,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        logger.info(f"Expiry notification prepared: {notification_content['subject']}")
        
        return jsonify({
            'success': True,
            'message': _('Expiry notification prepared for {0} users.').format(len(expiring_users)),
            'notification_preview': notification_content,
            'expiring_count': len(expiring_users)
        })
        
    except Exception as e:
        logger.error(f"Error sending expiry notification: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while preparing notification.')}), 500

# --- MULTI-ADMIN SUPPORT ---
@app.route('/api/admin/sessions', methods=['GET'])
def get_admin_sessions():
    """Get information about current admin sessions."""
    try:
        # In a full implementation, this would track actual admin sessions
        # For now, we'll return current connection info
        current_session = {
            'admin_id': 'current_admin',
            'connection_time': time.strftime('%Y-%m-%d %H:%M:%S'),
            'ip_address': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', 'Unknown'),
            'mikrotik_host': app_config['mikrotik']['host'],
            'connected': True
        }
        
        return jsonify({
            'success': True,
            'current_session': current_session,
            'total_sessions': 1
        })
        
    except Exception as e:
        logger.error(f"Error getting admin sessions: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching admin sessions.')}), 500

@app.route('/api/admin/activity-log', methods=['GET'])
def get_activity_log():
    """Get recent admin activity log."""
    try:
        # In a full implementation, this would return actual activity logs
        # For now, we'll return a sample log based on recent actions
        sample_activities = [
            {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'admin': 'current_admin',
                'action': 'login',
                'details': f"Connected to Mikrotik {app_config['mikrotik']['host']}",
                'ip_address': request.remote_addr
            },
            {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 300)),
                'admin': 'current_admin',
                'action': 'user_management',
                'details': 'Viewed user statistics',
                'ip_address': request.remote_addr
            }
        ]
        
        return jsonify({
            'success': True,
            'activities': sample_activities,
            'total_activities': len(sample_activities)
        })
        
    except Exception as e:
        logger.error(f"Error getting activity log: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching activity log.')}), 500

# --- REVENUE TRACKING AND ANALYTICS ---
@app.route('/api/analytics/revenue', methods=['GET'])
def get_revenue_analytics():
    """Get revenue analytics - Updated to use new revenue service."""
    try:
        if not REVENUE_TRACKING_ENABLED:
            # Fallback to old calculation if revenue service not available
            return jsonify({
                'success': True,
                'total_revenue': 0,
                'daily_revenue': 0,
                'message': 'Revenue tracking not enabled'
            })
        
        # Get revenue summary from new service
        summary = revenue_service.get_revenue_summary()
        
        return jsonify({
            'success': True,
            'total_revenue': summary['total'],
            'daily_revenue': summary['today'],
            'weekly_revenue': summary['week'],
            'monthly_revenue': summary['month'],
            'revenue_by_profile': summary['by_profile'],
            'currency': summary['currency'],
            'total_sales': summary['total_sales']
        })
        
    except Exception as e:
        logger.error(f"Error getting revenue analytics: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching revenue analytics.')}), 500

@app.route('/api/analytics/peak-usage', methods=['GET'])
def get_peak_usage_analytics():
    """Get peak usage analytics and patterns."""
    try:
        users = router_os_service.get_hotspot_users()
        active_sessions = router_os_service.get_active_sessions()
        
        # Analyze usage patterns
        usage_by_profile = {}
        total_data_usage = 0
        
        for user in users:
            profile = user.get('profile', 'default')
            bytes_in = int(user.get('bytes-in', '0') or '0')
            bytes_out = int(user.get('bytes-out', '0') or '0')
            total_bytes = bytes_in + bytes_out
            
            if profile not in usage_by_profile:
                usage_by_profile[profile] = {
                    'users': 0,
                    'total_bytes': 0,
                    'average_bytes': 0
                }
            
            usage_by_profile[profile]['users'] += 1
            usage_by_profile[profile]['total_bytes'] += total_bytes
            total_data_usage += total_bytes
        
        # Calculate averages
        for profile_data in usage_by_profile.values():
            if profile_data['users'] > 0:
                profile_data['average_bytes'] = profile_data['total_bytes'] / profile_data['users']
                profile_data['average_mb'] = round(profile_data['average_bytes'] / (1024**2), 2)
                profile_data['total_gb'] = round(profile_data['total_bytes'] / (1024**3), 2)
        
        # Current session analysis
        current_usage = {
            'active_sessions': len(active_sessions),
            'peak_concurrent': len(active_sessions),  # This would track historical peaks
            'current_load': 'Normal' if len(active_sessions) < 20 else 'High'
        }
        
        return jsonify({
            'success': True,
            'peak_usage_analytics': {
                'total_data_usage_gb': round(total_data_usage / (1024**3), 2),
                'usage_by_profile': usage_by_profile,
                'current_usage': current_usage,
                'peak_hours': '18:00-22:00',  # This would be calculated from actual data
                'busiest_day': 'Friday'  # This would be calculated from actual data
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting peak usage analytics: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching peak usage analytics.')}), 500

# --- VOUCHER TEMPLATE MANAGEMENT ---
@app.route('/api/vouchers/templates', methods=['GET'])
def get_voucher_templates():
    """Get available voucher templates."""
    try:
        templates = {
            'default': {
                'name': 'Default',
                'description': 'Simple clean design',
                'header_content': 'WiFi Access',
                'header_color': '#007bff',
                'preview_url': '/static/templates/default-preview.png'
            },
            'business': {
                'name': 'Business',
                'description': 'Professional corporate design',
                'header_content': '🏢 Business WiFi',
                'header_color': '#2c3e50',
                'preview_url': '/static/templates/business-preview.png'
            },
            'cafe': {
                'name': 'Cafe',
                'description': 'Warm coffee shop design',
                'header_content': '☕ Cafe WiFi',
                'header_color': '#8b4513',
                'preview_url': '/static/templates/cafe-preview.png'
            },
            'hotel': {
                'name': 'Hotel',
                'description': 'Elegant hospitality design',
                'header_content': '🏨 Hotel WiFi',
                'header_color': '#1e3a8a',
                'preview_url': '/static/templates/hotel-preview.png'
            }
        }
        
        return jsonify({
            'success': True,
            'templates': templates
        })
        
    except Exception as e:
        logger.error(f"Error fetching voucher templates: {e}")
        return jsonify({'success': False, 'message': _('An error occurred while fetching templates.')}), 500

# --- CUSTOM BRANDING AND LOGO MANAGEMENT ---
@app.route('/api/branding/upload-logo', methods=['POST'])
def upload_logo():
    """Upload custom logo for vouchers."""
    try:
        if 'logo' not in request.files:
            return jsonify({'success': False, 'message': _('No logo file provided.')}), 400
        
        logo_file = request.files['logo']
        if logo_file.filename == '':
            return jsonify({'success': False, 'message': _('No logo file selected.')}), 400
        
        # Validate file type
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
        file_extension = logo_file.filename.rsplit('.', 1)[1].lower() if '.' in logo_file.filename else ''
        
        if file_extension not in allowed_extensions:
            return jsonify({'success': False, 'message': _('Invalid file type. Use PNG, JPG, JPEG, or GIF.')}), 400
        
        # Create uploads directory if it doesn't exist
        uploads_dir = os.path.join(get_base_path(), 'uploads')
        os.makedirs(uploads_dir, exist_ok=True)
        
        # Save logo file
        logo_filename = f"logo.{file_extension}"
        logo_path = os.path.join(uploads_dir, logo_filename)
        logo_file.save(logo_path)
        
        logger.info(f"Logo uploaded successfully: {logo_filename}")
        
        return jsonify({
            'success': True,
            'message': _('Logo uploaded successfully.'),
            'logo_filename': logo_filename,
            'logo_url': f'/uploads/{logo_filename}'
        })
        
    except Exception as e:
        logger.error(f"Error uploading logo: {str(e)}")
        return jsonify({'success': False, 'message': _('An error occurred while uploading logo.')}), 500

@app.route('/api/branding/settings', methods=['GET', 'POST'])
def branding_settings():
    """Get or update branding settings."""
    branding_file = os.path.join(get_base_path(), 'branding.json')
    
    if request.method == 'GET':
        try:
            if os.path.exists(branding_file):
                with open(branding_file, 'r') as f:
                    branding_data = json.load(f)
            else:
                branding_data = {
                    'company_name': 'The IT Dad',
                    'contact_phone': '+211 923 616 820',
                    'contact_email': 'justinkulang@gmail.com',
                    'logo_url': '',
                    'voucher_template': 'default',
                    'primary_color': '#007bff'
                }
            
            return jsonify({'success': True, 'branding': branding_data})
            
        except Exception as e:
            logger.error(f"Error getting branding settings: {str(e)}")
            return jsonify({'success': False, 'message': _('An error occurred while fetching branding settings.')}), 500
    
    elif request.method == 'POST':
        try:
            data = request.json
            
            # Update branding settings
            branding_data = {
                'company_name': data.get('company_name', 'The IT Dad'),
                'contact_phone': data.get('contact_phone', '+211 923 616 820'),
                'contact_email': data.get('contact_email', 'justinkulang@gmail.com'),
                'logo_url': data.get('logo_url', ''),
                'voucher_template': data.get('voucher_template', 'default'),
                'primary_color': data.get('primary_color', '#007bff'),
                'updated_at': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Save branding settings
            with open(branding_file, 'w') as f:
                json.dump(branding_data, f, indent=2)
            
            logger.info("Branding settings updated successfully")
            
            return jsonify({
                'success': True,
                'message': _('Branding settings updated successfully.'),
                'branding': branding_data
            })
            
        except Exception as e:
            logger.error(f"Error updating branding settings: {str(e)}")
            return jsonify({'success': False, 'message': _('An error occurred while updating branding settings.')}), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files."""
    uploads_dir = os.path.join(get_base_path(), 'uploads')
    return send_from_directory(uploads_dir, filename)

# --- Profile Management Routes ---
@app.route('/api/profiles', methods=['GET'])
def get_profiles_route():
    profiles = router_os_service.get_user_profiles()
    return jsonify({'profiles': profiles})

@app.route('/api/profiles', methods=['POST'])
def create_profile_route():
    data = request.json
    if not data.get('name'):
        return jsonify({'success': False, 'message': 'Profile name is required.'}), 400
    success, message = router_os_service.create_hotspot_profile(data)
    return jsonify({'success': success, 'message': message})

@app.route('/api/profiles/<profile_id>', methods=['PUT'])
def edit_profile_route(profile_id: str):
    data = request.json
    if not data:
        return jsonify({'success': False, 'message': 'No data provided for update.'}), 400
    success, message = router_os_service.edit_hotspot_profile(profile_id, data)
    return jsonify({'success': success, 'message': message})

@app.route('/api/profiles/<profile_id>', methods=['DELETE'])
def delete_profile_route(profile_id: str):
    success, message = router_os_service.delete_hotspot_profile(profile_id)
    return jsonify({'success': success, 'message': message})

# --- UNIFIED EXPORT ROUTE ---
@app.route('/api/export-users', methods=['GET', 'POST'])
def export_users_route():
    export_format = request.args.get('format', 'json').lower()
    profile_filter = request.args.get('profile_filter')

    users = router_os_service.get_hotspot_users()

    if profile_filter:
        users = [user for user in users if user.get('profile') == profile_filter]

    if not users:
        return "No users found for the selected criteria.", 404

    if export_format == 'json':
        return jsonify(users)

    elif export_format == 'excel':
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils.dataframe import dataframe_to_rows
            import pandas as pd
            
            # Create DataFrame
            df_data = []
            for user in users:
                df_data.append({
                    'Username': user.get('name', ''),
                    'Password': user.get('password', ''),
                    'Profile': user.get('profile', ''),
                    'Status': 'Disabled' if user.get('disabled') == 'true' else 'Active',
                    'Time Limit': user.get('limit-uptime', 'Unlimited'),
                    'Data Limit': format_bytes_for_export(user.get('limit-bytes-total')),
                    'Uptime': user.get('uptime', '0s'),
                    'Data In (MB)': round(int(user.get('bytes-in', '0') or '0') / (1024**2), 2),
                    'Data Out (MB)': round(int(user.get('bytes-out', '0') or '0') / (1024**2), 2),
                    'Total Data (MB)': round((int(user.get('bytes-in', '0') or '0') + int(user.get('bytes-out', '0') or '0')) / (1024**2), 2),
                    'Comment': user.get('comment', '')
                })
            
            df = pd.DataFrame(df_data)
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Users', index=False)
                
                # Get workbook and worksheet
                workbook = writer.book
                worksheet = writer.sheets['Users']
                
                # Style the header
                header_font = Font(bold=True, color="FFFFFF")
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                
                for cell in worksheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal="center")
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            output.seek(0)
            return Response(
                output.getvalue(),
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-disposition": f"attachment; filename=users_{profile_filter or 'all'}.xlsx"}
            )
            
        except ImportError:
            logger.warning("Excel export attempted but openpyxl/pandas not available")
            return jsonify({"success": False, "message": _("Excel export not available. Missing required libraries.")}), 501
        except Exception as e:
            logger.error(f"Error generating Excel export: {e}")
            return jsonify({"success": False, "message": _("Excel export failed: %s") % str(e)}), 500

    elif export_format == 'csv':
        si = io.StringIO()
        cw = csv.writer(si)
        headers = [
            'Username', 'Password', 'Profile', 'Time Limit',
            'Total Data Limit', 'Comment', 'Disabled'
        ]
        cw.writerow(headers)
        for user in users:
            row = [
                user.get('name', ''), user.get('password', ''), user.get('profile', ''),
                user.get('limit-uptime', 'Unlimited'),
                format_bytes_for_export(user.get('limit-bytes-total')),
                user.get('comment', ''), user.get('disabled', 'false')
            ]
            cw.writerow(row)
        output = si.getvalue()
        return Response(output, mimetype="text/csv", headers={"Content-disposition": f"attachment; filename=users_{profile_filter or 'all'}.csv"})

    elif export_format == 'html_voucher' or export_format == 'pdf_voucher':
        # Prepare data for the generator function
        vouchers_data = [
            {'username': u.get('name'), 'password': u.get('password')} for u in users
        ]
        login_url = app_config['mikrotik'].get('hotspot_login_url', '')

        if export_format == 'pdf_voucher':
            if not WEASYPRINT_AVAILABLE:
                return jsonify({"success": False, "message": _("PDF generation is disabled. Please install system dependencies for WeasyPrint and restart the application.")}), 501
            
            # Limit the number of vouchers to prevent timeout (max 44 vouchers per page, max 2 pages = 88)
            if len(vouchers_data) > 88:
                logger.warning(f"Too many vouchers for PDF export: {len(vouchers_data)}. Limiting to first 88 (2 pages).")
                vouchers_data = vouchers_data[:88]
            elif len(vouchers_data) == 0:
                return jsonify({"success": False, "message": _("No users found for PDF export.")}), 404
            
            logger.info(f"Generating PDF for {len(vouchers_data)} vouchers...")
            
            # Generate HTML without the print button for PDF
            html_content = _generate_vouchers_page_html(vouchers_data, login_url, include_print_button=False)
            
            # Use ReportLab for export route as it's faster and more reliable for large batches
            try:
                logger.info("Using ReportLab for PDF generation from export route (faster for large batches)...")
                pdf_file = _generate_vouchers_pdf_reportlab(vouchers_data, login_url, None)
                logger.info("ReportLab PDF generation successful from export route")
                return Response(
                    pdf_file, 
                    mimetype="application/pdf", 
                    headers={"Content-disposition": f"attachment; filename=vouchers_{profile_filter or 'all'}.pdf"}
                )
            except Exception as e:
                logger.error(f"ReportLab PDF generation failed from export route: {e}")
                # Fallback to WeasyPrint if ReportLab fails
                try:
                    logger.info("ReportLab failed, trying WeasyPrint as fallback...")
                    html_doc = WeasyHTML(string=html_content, base_url=request.url_root)
                    pdf_file = html_doc.write_pdf()
                    logger.info("WeasyPrint PDF generation successful from export route")
                    return Response(
                        pdf_file, 
                        mimetype="application/pdf", 
                        headers={"Content-disposition": f"attachment; filename=vouchers_{profile_filter or 'all'}.pdf"}
                    )
                except Exception as e2:
                    logger.error(f"Both PDF generation methods failed from export route: {e2}")
                    return jsonify({"success": False, "message": _("PDF generation failed: %s") % str(e)}), 500
        else: # html_voucher
            # Generate HTML with the print button for direct viewing
            html_content = _generate_vouchers_page_html(vouchers_data, login_url, include_print_button=True)
            return Response(html_content, mimetype="text/html")

    else:
        return jsonify({"success": False, "message": _("Invalid export format.")}), 400

@app.route('/api/analytics/basic_summary', methods=['GET'])
def get_basic_analytics_summary_route():
    try:
        # The require_mikrotik_connection before_request handler should ensure
        # that a connection is available before this route is hit.
        logger.info("API: Fetching basic bandwidth analytics.")
        analytics_data = router_os_service.get_basic_bandwidth_analytics()
        return jsonify(analytics_data)
        
    except Exception as e:
        logger.error(f"API: Error fetching basic analytics: {str(e)}")
        return jsonify({'success': False, 'message': _('A server error occurred while fetching analytics: %s') % str(e)}), 500

@app.route('/api/translations')
def get_translations():
    # Define all keys that the JavaScript side will need.
    # Using explicit keys allows for easier management and extraction for .po files.
    translations = {
        # Common alerts & messages
        'Loading...': _('Loading...'),
        'Successfully connected! Redirecting...': _('Successfully connected! Redirecting...'),
        'Connection failed. Please check details and try again.': _('Connection failed. Please check details and try again.'),
        'Network error or server is unreachable.': _('Network error or server is unreachable.'),
        'Operation successful': _('Operation successful'),
        'Operation failed': _('Operation failed'),
        'Are you sure?': _('Are you sure?'),
        'Saved': _('Saved'),
        'Deleted': _('Deleted'),
        'Updated': _('Updated'),
        'Created': _('Created'),
        'Connected': _('Connected'),
        'Disconnected': _('Disconnected'),
        'Connection test failed. Router might be unreachable.': _('Connection test failed. Router might be unreachable.'),
        'Configuration saved! Testing new connection...': _('Configuration saved! Testing new connection...'),
        'User created successfully!': _('User created successfully!'),
        'User updated successfully!': _('User updated successfully!'),
        'Profile updated successfully!': _('Profile updated successfully!'),
        'Profile created successfully!': _('Profile created successfully!'),
        'No users match the criteria.': _('No users match the criteria.'),
        'No active sessions found.': _('No active sessions found.'),
        'Could not load users.': _('Could not load users.'),
        'Could not load sessions.': _('Could not load sessions.'),
        'No profiles found.': _('No profiles found.'),
        'Loading users...': _('Loading users...'),
        'Loading sessions...': _('Loading sessions...'),
        'Loading profiles...': _('Loading profiles...'),
        'Loading analytics data...': _('Loading analytics data...'),
        'Total Data Transferred: Loading...': _('Total Data Transferred: Loading...'),
        'Could not load top user data.': _('Could not load top user data.'),
        'Could not load profile usage data.': _('Could not load profile usage data.'),
        'No user data usage available.': _('No user data usage available.'),
        'No profile usage data available.': _('No profile usage data available.'),
        'Total Data Transferred: Error loading data': _('Total Data Transferred: Error loading data'),
        'Connect': _('Connect'),
        'Connecting...': _('Connecting...'),
        'Refresh': _('Refresh'),
        'Test': _('Test'),
        'Testing...': _('Testing...'),
        'Save': _('Save'),
        'Saving...': _('Saving...'),
        'Delete': _('Delete'),
        'Deleting...': _('Deleting...'),
        'Disconnect': _('Disconnect'),
        'Disconnecting...': _('Disconnecting...'),
        'Add Profile': _('Add Profile'),
        'Edit Profile': _('Edit Profile'),
        'confirmLogout': _('Are you sure you want to logout?'),
        'confirmDeleteUser': _('Are you sure you want to delete user "{0}"?'),
        'confirmDisconnectUser': _('Are you sure you want to disconnect user "{0}"?'),
        'confirmDeleteProfile': _('Are you sure you want to delete profile "{0}"? This cannot be undone.'),
        'confirmDeleteExpiredUsers': _('Are you sure you want to find and delete ALL expired users? This action is permanent.'),
        'No generated voucher data available to view.': _('No generated voucher data available to view.'),
        'Hotspot Login URL is not set in Settings (under the Settings Tab). QR Codes cannot be generated for viewing if this is missing.': _('Hotspot Login URL is not set in Settings (under the Settings Tab). QR Codes cannot be generated for viewing if this is missing.'),
        'No generated voucher data available for PDF export.': _('No generated voucher data available for PDF export.'),
        'Hotspot Login URL is not set in Settings. QR Codes might be omitted in the PDF if this URL is required by the backend for them.': _('Hotspot Login URL is not set in Settings. QR Codes might be omitted in the PDF if this URL is required by the backend for them.'),
        'Unlimited': _('Unlimited'),
        'All Profiles': _('All Profiles'),
        'Select Profile': _('Select Profile'),
        'Disabled': _('Disabled'),
        'Active': _('Active'),
        'Logout failed unexpectedly. Please try again.': _('Logout failed unexpectedly. Please try again.'),
        'Expected JSON response from server for {0}, but received {1}.': _('Expected JSON response from server for {0}, but received {1}.'),
        'Total Data Transferred: {0}': _('Total Data Transferred: {0}'),
        'Edit User: {0}': _('Edit User: {0}'),
        'Edit Profile: {0}': _('Edit Profile: {0}'),
        'Add New Profile': _('Add New Profile'),
        'Profile {0} created successfully!': _('Profile {0} created successfully!'),
        'Profile {0} updated successfully!': _('Profile {0} updated successfully!'),
        'User "{0}" deleted.': _('User "{0}" deleted.'),
        'User disconnected.': _('User disconnected.'),
        'Profile "{0}" deleted.': _('Profile "{0}" deleted.'),
        'HTTP error! status: {0}': _('HTTP error! status: {0}'),
        'Connection failed (Error {0}). Please check details and try again.': _('Connection failed (Error {0}). Please check details and try again.'),

        # New keys for delete features
        'Delete Users by Profile': _('Delete Users by Profile'), # Title and button text
        'Select Profile to Delete Users From:': _('Select Profile to Delete Users From:'),
        'Delete Users by Active Status': _('Delete Users by Active Status'), # Title and button text
        'Select User Status to Delete:': _('Select User Status to Delete:'),
        'Active Users': _('Active Users'), # Option in select
        'Disabled Users': _('Disabled Users'), # Option in select
        '-- Select Profile --': _('-- Select Profile --'), # Default option for profile select
        '-- Select Status --': _('-- Select Status --'), # Default option for status select
        
        # JavaScript alert/confirm messages
        'Please select a profile to delete users from.': _('Please select a profile to delete users from.'),
        'Are you sure you want to delete ALL users from profile "{0}"? This action cannot be undone and is permanent.': _('Are you sure you want to delete ALL users from profile "{0}"? This action cannot be undone and is permanent.'),
        'Please select a user status to delete.': _('Please select a user status to delete.'),
        'Are you sure you want to delete all {0} users? This action cannot be undone and is permanent.': _('Are you sure you want to delete all {0} users? This action cannot be undone and is permanent.'),
        
        # Messages from backend that might be displayed via showAlert if not already translated by Flask
        # These are examples; actual messages from backend routes are already wrapped in _()
        # 'Successfully deleted {0} user(s) from profile "{1}".': _('Successfully deleted {0} user(s) from profile "{1}".'),
        # 'Successfully deleted {0} {1} user(s).': _('Successfully deleted {0} {1} user(s).'),
        # 'Failed to delete users from profile "{0}".': _('Failed to delete users from profile "{0}".'),
        # 'Failed to delete {0} user(s).': _('Failed to delete {0} user(s).'),
        'Operation failed, no users deleted.': _('Operation failed, no users deleted.'),
        'Successfully processed users for profile {0}. Deleted {1} user(s).': _('Successfully processed users for profile {0}. Deleted {1} user(s).'),
        'Failed to delete users from profile {0}.': _('Failed to delete users from profile {0}.'),
        'Successfully processed {0} users. Deleted {1} user(s).': _('Successfully processed {0} users. Deleted {1} user(s).'),
        'Failed to delete {0} users.': _('Failed to delete {0} users.')

    }
    return jsonify(translations)

# --- SYSTEM HEALTH AND MONITORING ---
@app.route('/api/system/health', methods=['GET'])
def get_system_health():
    """Get comprehensive system health information."""
    try:
        health_info = {
            'status': 'healthy',
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'mikrotik_connection': False,
            'features': {
                'pdf_export': WEASYPRINT_AVAILABLE,
                'qr_codes': QRCODE_AVAILABLE,
                'excel_export': False,
                'backup_restore': True
            },
            'statistics': {
                'uptime': time.time() - app.start_time if hasattr(app, 'start_time') else 0,
                'total_requests': 0,  # Could be tracked with middleware
                'error_count': 0
            }
        }
        
        # Test Mikrotik connection
        try:
            api = get_mikrotik_api()
            if api:
                health_info['mikrotik_connection'] = True
                api.close()
        except Exception:
            health_info['mikrotik_connection'] = False
            health_info['status'] = 'degraded'
        
        # Test Excel export capability
        try:
            import openpyxl
            import pandas as pd
            health_info['features']['excel_export'] = True
        except ImportError:
            health_info['features']['excel_export'] = False
        
        return jsonify({
            'success': True,
            'health': health_info
        })
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        return jsonify({
            'success': False,
            'health': {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
        }), 500

@app.route('/api/export-existing-users-vouchers', methods=['POST'])
def export_existing_users_vouchers():
    """Export existing users as customized vouchers."""
    try:
        logger.info("=== Custom Voucher Export Request Received ===")
        data = request.json
        user_filter = data.get('user_filter', 'all')  # all, profile, selected
        profile_filter = data.get('profile_filter', '')
        selected_users = data.get('selected_users', [])
        template = data.get('template', 'default')
        branding = data.get('branding', {})
        
        logger.info(f"Filter: {user_filter}, Profile: {profile_filter}")
        logger.info(f"Template: {template}, Branding: {branding}")
        
        # Get users from Mikrotik
        api = get_mikrotik_api()
        if not api:
            return jsonify({'success': False, 'message': _('Unable to connect to Mikrotik router.')}), 500
        
        try:
            # Get all users
            all_users = list(api.path('ip', 'hotspot', 'user').select('name', 'password', 'profile', 'disabled'))
            
            # Filter users based on criteria
            filtered_users = []
            for user in all_users:
                username = user.get('name', '')
                user_profile = user.get('profile', '')
                
                # Apply filters
                if user_filter == 'profile' and profile_filter:
                    if user_profile != profile_filter:
                        continue
                elif user_filter == 'selected' and selected_users:
                    if username not in selected_users:
                        continue
                
                filtered_users.append({
                    'username': username,
                    'password': user.get('password', ''),
                    'profile': user_profile,
                    'template': template,
                    'branding': branding
                })
            
            if not filtered_users:
                return jsonify({'success': False, 'message': _('No users found matching the criteria.')}), 400
            
            # Generate vouchers data
            vouchers_data = []
            for user in filtered_users:
                vouchers_data.append({
                    'username': user['username'],
                    'password': user['password']
                })
            
            # Generate PDF
            hotspot_login_url = app_config['mikrotik'].get('hotspot_login_url', 'http://hotspot.setup/login')
            
            try:
                # Try WeasyPrint with custom branding
                if WEASYPRINT_AVAILABLE:
                    html_content = _generate_vouchers_page_html(vouchers_data, hotspot_login_url, include_print_button=False, template=template, branding=branding)
                    html_doc = WeasyHTML(string=html_content, base_url=request.url_root)
                    pdf_file = html_doc.write_pdf()
                    
                    return Response(
                        pdf_file,
                        mimetype="application/pdf",
                        headers={"Content-disposition": f"attachment; filename=existing_users_vouchers_{template}.pdf"}
                    )
                else:
                    # Fallback to ReportLab with branding support
                    pdf_file = _generate_vouchers_pdf_reportlab(vouchers_data, hotspot_login_url, branding)
                    
                    return Response(
                        pdf_file,
                        mimetype="application/pdf",
                        headers={"Content-disposition": f"attachment; filename=existing_users_vouchers_{template}.pdf"}
                    )
                
            except Exception as e:
                logger.error(f"PDF generation failed: {e}")
                return jsonify({'success': False, 'message': _('PDF generation failed.')}), 500
            
        finally:
            if api:
                api.close()
                
    except Exception as e:
        logger.error(f"Error exporting existing users vouchers: {e}")
        return jsonify({'success': False, 'message': _('An error occurred while exporting vouchers.')}), 500

# --- ADVANCED USER SEARCH AND FILTERING ---
@app.route('/api/users/search', methods=['POST'])
def search_users():
    """Advanced user search with multiple filters."""
    try:
        data = request.json or {}
        search_term = data.get('search_term', '').strip()
        profile_filter = data.get('profile', '')
        status_filter = data.get('status', '')  # active, disabled, expired
        limit = int(data.get('limit', 100))
        
        # Use the existing get_users logic for consistency
        api = get_mikrotik_api()
        if not api:
            return jsonify({'success': False, 'message': _('Unable to connect to Mikrotik router.')}), 500
        
        try:
            # Get all users using the same method as the main users endpoint
            users_data = list(api.path('ip', 'hotspot', 'user').select('name', 'profile', 'disabled', 'comment', 'password'))
            
            # Apply filters
            filtered_users = []
            for user in users_data:
                user_name = user.get('name', '')
                user_profile = user.get('profile', '')
                user_disabled = user.get('disabled', 'false')
                user_comment = user.get('comment', '')
                
                # Search term filter (search in name and comment)
                if search_term:
                    search_lower = search_term.lower()
                    user_name_str = str(user_name).lower()
                    user_comment_str = str(user_comment).lower()
                    if (search_lower not in user_name_str and 
                        search_lower not in user_comment_str):
                        continue
                
                # Profile filter
                if profile_filter and user_profile != profile_filter:
                    continue
                
                # Status filter
                if status_filter:
                    is_disabled = user_disabled == 'true'
                    if status_filter == 'disabled' and not is_disabled:
                        continue
                    elif status_filter == 'active' and is_disabled:
                        continue
                
                filtered_users.append({
                    'name': user_name,
                    'profile': user_profile,
                    'disabled': user_disabled == 'true',
                    'comment': user_comment,
                    'password': user.get('password', '')
                })
                
                # Limit results
                if len(filtered_users) >= limit:
                    break
            
            return jsonify({
                'success': True,
                'users': filtered_users,
                'total': len(filtered_users),
                'search_term': search_term,
                'filters_applied': {
                    'profile': profile_filter,
                    'status': status_filter,
                    'limit': limit
                }
            })
            
        finally:
            api.close()
            
    except Exception as e:
        logger.error(f"Error in user search: {e}")
        return jsonify({'success': False, 'message': _('An error occurred during search.')}), 500



# Production configuration (only applied when not running via WSGI)
if __name__ == '__main__':
    # Set start time for uptime tracking
    app.start_time = time.time()
    # Check if we should apply production configuration
    import os
    if os.getenv('FLASK_ENV') == 'production' or os.path.exists('.env'):
        try:
            from config_prod import configure_production_app
            app = configure_production_app(app)
            logger.info("Production configuration loaded")
        except ImportError:
            logger.warning("Production configuration not available, running with default settings")
    
    server_config = app_config['server']
    print("="*40)
    print(_("  Mikrotik Hotspot Management System v2"))
    print("="*40)
    print(f"\n✅ {_('Dashboard available at:')} http://{server_config['host']}:{server_config['port']}")
    
    # Use production settings if available
    debug_mode = server_config.get('debug', True)
    if os.getenv('SERVER_DEBUG'):
        debug_mode = os.getenv('SERVER_DEBUG', 'false').lower() == 'true'
    
    app.run(host=server_config['host'], port=server_config['port'], debug=debug_mode)