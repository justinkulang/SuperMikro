"""
PDF Generation Service
Handles voucher PDF generation with WeasyPrint and ReportLab fallback
"""

import io
import logging
from typing import List, Dict, Any, Optional
import base64

logger = logging.getLogger(__name__)

# Try to import PDF generation libraries
try:
    from weasyprint import HTML as WeasyHTML
    WEASYPRINT_AVAILABLE = True
    logger.info("WeasyPrint loaded successfully")
except (ImportError, OSError) as e:
    WEASYPRINT_AVAILABLE = False
    logger.warning(f"WeasyPrint not available: {e}")

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    REPORTLAB_AVAILABLE = True
    logger.info("ReportLab loaded successfully")
except ImportError as e:
    REPORTLAB_AVAILABLE = False
    logger.warning(f"ReportLab not available: {e}")

try:
    import qrcode
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.moduledrawers import RoundedModuleDrawer
    QRCODE_AVAILABLE = True
    logger.info("QRCode library loaded successfully")
except ImportError:
    QRCODE_AVAILABLE = False
    logger.warning("QRCode library not available")


class PDFGenerator:
    """Service for generating PDF vouchers"""
    
    @staticmethod
    def generate_qr_code_base64(login_url: str, username: str, password: str) -> Optional[str]:
        """Generate QR code as base64 string"""
        if not QRCODE_AVAILABLE:
            return None
        
        try:
            # Create WiFi connection string
            qr_data = f"{login_url}?username={username}&password={password}"
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=1,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return img_base64
        except Exception as e:
            logger.error(f"Error generating QR code: {e}")
            return None
    
    @staticmethod
    def generate_voucher_html(vouchers: List[Dict[str, Any]], 
                             hotspot_login_url: str,
                             include_print_button: bool = True,
                             template: str = 'default',
                             branding: Optional[Dict[str, Any]] = None) -> str:
        """Generate HTML for vouchers"""
        
        html_parts = ["""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Hotspot Vouchers</title>
    <style>
        @page { size: A4 portrait; margin: 5mm; }
        body {
            margin: 0; padding: 0;
            font-family: 'Segoe UI', Arial, sans-serif;
            background-color: #f4f4f9;
            color: #333333;
            -webkit-print-color-adjust: exact;
        }
        .print-button-container { text-align: center; padding: 20px; }
        .print-button {
            padding: 12px 25px; background-color: #007bff; color: #fff;
            border: none; border-radius: 5px; font-size: 16px;
            cursor: pointer; transition: background-color 0.2s;
        }
        .print-button:hover { background-color: #0056b3; }
        .voucher-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            grid-template-rows: repeat(11, 1fr);
            gap: 1.5mm; width: 210mm; height: 297mm;
            padding: 5mm; box-sizing: border-box;
            margin: 0 auto; page-break-after: always;
        }
        .voucher {
            width: 48mm; height: 25mm;
            background-color: #fff; border: 0.5px solid #333;
            border-radius: 2px; box-sizing: border-box;
            display: flex; flex-direction: column;
            page-break-inside: avoid; overflow: hidden;
            font-size: 7pt;
        }
        .voucher-header {
            background-color: #fff; color: #007bff;
            border-bottom: 0.5px solid #007bff;
            padding: 1mm; text-align: center;
            font-weight: bold; font-size: 6pt;
            display: flex; align-items: center;
            justify-content: center; min-height: 4mm;
            line-height: 1;
        }
        .voucher-content {
            display: flex; flex-grow: 1; padding: 1mm;
            justify-content: space-between; align-items: center;
        }
        .voucher-qr {
            width: 12mm; height: 12mm;
            display: flex; align-items: center;
            justify-content: center; padding: 0.5mm;
        }
        .voucher-qr img {
            max-width: 100%; max-height: 100%;
            border-radius: 1px;
        }
        .voucher-details {
            flex-grow: 1; font-size: 4.5pt; color: #000000;
            display: flex; flex-direction: column;
            justify-content: center; gap: 0.3mm;
            padding-left: 1mm;
        }
        .voucher-details p { margin: 0; line-height: 1.1; }
        .voucher-details strong { color: #333; font-weight: 500; font-size: 4pt; }
        .voucher-details span {
            font-family: 'Courier New', monospace;
            color: #000000; background-color: #ffffff;
            border: 0.5px solid #007bff;
            padding: 0.3mm 0.8mm; border-radius: 1px;
            font-weight: bold; font-size: 4.5pt;
            word-break: break-all; display: inline-block;
            line-height: 1.1;
            text-align: center; margin: 0.1mm 0;
        }
        .voucher-details .info-line {
            font-size: 4pt; color: #555;
            margin: 0.2mm 0;
        }
        .voucher-footer {
            font-size: 4pt; color: #555;
            text-align: center; padding: 0.5mm;
            border-top: 0.5px solid #eee;
            min-height: 3mm; line-height: 1;
            display: flex; align-items: center;
            justify-content: center;
        }
        @media print {
            @page { size: A4 portrait; margin: 3mm; }
            body { margin: 0; padding: 0; background-color: #fff; }
            .print-button-container { display: none; }
            .voucher { border: 0.5px solid #333; }
            .voucher-details span {
                color: #000000 !important;
                background-color: #ffffff !important;
                border: 0.5px solid #000000 !important;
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
        
        html_parts.append('<div class="voucher-grid">')
        
        for voucher in vouchers:
            username = voucher.get('username', 'N/A')
            password = voucher.get('password', 'N/A')
            qr_code_b64 = None
            
            if QRCODE_AVAILABLE and hotspot_login_url:
                qr_code_b64 = PDFGenerator.generate_qr_code_base64(
                    hotspot_login_url, username, password
                )
            
            # Determine header content and styling
            if branding and branding.get('business_name'):
                header_content = branding.get('business_name', 'WiFi Access')
                header_color = branding.get('primary_color', '#007bff')
                contact_phone = branding.get('contact_phone', '')
                contact_email = branding.get('contact_email', '')
                business_website = branding.get('business_website', '')
            else:
                # Template-based styling
                templates = {
                    'business': ("🏢 Business WiFi", "#2c3e50"),
                    'cafe': ("☕ Cafe WiFi", "#8b4513"),
                    'hotel': ("🏨 Hotel WiFi", "#1e3a8a"),
                    'modern': ("WiFi Access", "#6c5ce7"),
                    'colorful': ("🌈 Free WiFi", "#fd79a8"),
                    'default': ("📶 WiFi Access", "#007bff")
                }
                header_content, header_color = templates.get(template, templates['default'])
                contact_phone = '+211 923 616 820'
                contact_email = 'justinkulang@gmail.com'
                business_website = ''
            
            html_parts.append(f"""
<div class="voucher">
    <div class="voucher-header" style="color: {header_color}; border-bottom-color: {header_color};">
        {header_content}
    </div>
    <div class="voucher-content">
        <div class="voucher-qr">
""")
            
            if qr_code_b64:
                html_parts.append(f'<img src="data:image/png;base64,{qr_code_b64}" alt="QR">')
            else:
                html_parts.append('<div style="font-size:0.8em;color:#aaa;">QR N/A</div>')
            
            html_parts.append(f"""
        </div>
        <div class="voucher-details">
            <p><strong>User:</strong> <span>{username}</span></p>
            <p><strong>Pass:</strong> <span>{password}</span></p>
            <p class="info-line"><strong>Profile:</strong> {voucher.get('profile', 'N/A')}</p>
            <p class="info-line"><strong>Price:</strong> {voucher.get('price', 'N/A')} | <strong>Valid:</strong> {voucher.get('validity', 'N/A')}</p>
        </div>
    </div>
    <div class="voucher-footer">
""")
            
            footer_parts = []
            if contact_phone:
                footer_parts.append(f"📞 {contact_phone}")
            if contact_email:
                footer_parts.append(f"✉️ {contact_email}")
            if business_website:
                footer_parts.append(f"🌐 {business_website}")
            
            html_parts.append(" | ".join(footer_parts) if footer_parts else "WiFi Voucher")
            
            html_parts.append("""
    </div>
</div>
""")
        
        html_parts.append("</div></body></html>")
        return ''.join(html_parts)
    
    @staticmethod
    def generate_pdf_weasyprint(html_content: str) -> bytes:
        """Generate PDF using WeasyPrint"""
        if not WEASYPRINT_AVAILABLE:
            raise Exception("WeasyPrint is not available")
        
        try:
            html_doc = WeasyHTML(string=html_content)
            pdf_bytes = html_doc.write_pdf()
            logger.info("PDF generated successfully with WeasyPrint")
            return pdf_bytes
        except Exception as e:
            logger.error(f"WeasyPrint PDF generation failed: {e}")
            raise
    
    @staticmethod
    def generate_pdf_reportlab(vouchers: List[Dict[str, Any]]) -> bytes:
        """Generate PDF using ReportLab as fallback"""
        if not REPORTLAB_AVAILABLE:
            raise Exception("ReportLab is not available")
        
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer, pagesize=A4,
                rightMargin=3*mm, leftMargin=3*mm,
                topMargin=3*mm, bottomMargin=3*mm
            )
            
            voucher_data = []
            for i in range(0, len(vouchers), 4):
                row = []
                for j in range(4):
                    if i + j < len(vouchers):
                        voucher = vouchers[i + j]
                        username = voucher.get('username', 'N/A')
                        password = voucher.get('password', 'N/A')
                        profile = voucher.get('profile', 'N/A')
                        price = voucher.get('price', 'N/A')
                        validity = voucher.get('validity', 'N/A')
                        voucher_text = f"WiFi Access\nUser: {username}\nPass: {password}\nProfile: {profile}\nPrice: {price} | Valid: {validity}"
                        row.append(voucher_text)
                    else:
                        row.append("")
                voucher_data.append(row)
            
            if voucher_data:
                col_width = 48*mm
                row_height = 25*mm
                
                table = Table(voucher_data, 
                            colWidths=[col_width]*4,
                            rowHeights=[row_height]*len(voucher_data))
                table.setStyle(TableStyle([
                    ('BORDER', (0, 0), (-1, -1), 0.5, colors.black),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 6),
                    ('LEFTPADDING', (0, 0), (-1, -1), 1*mm),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 1*mm),
                    ('TOPPADDING', (0, 0), (-1, -1), 1*mm),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 1*mm),
                ]))
                
                doc.build([table])
            
            buffer.seek(0)
            logger.info("PDF generated successfully with ReportLab")
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"ReportLab PDF generation failed: {e}")
            raise
    
    @staticmethod
    def generate_voucher_pdf(vouchers: List[Dict[str, Any]],
                            hotspot_login_url: str,
                            template: str = 'default',
                            branding: Optional[Dict[str, Any]] = None) -> bytes:
        """Generate voucher PDF with automatic fallback"""
        
        # Try ReportLab first (faster and more reliable)
        if REPORTLAB_AVAILABLE:
            try:
                return PDFGenerator.generate_pdf_reportlab(vouchers)
            except Exception as e:
                logger.warning(f"ReportLab failed, trying WeasyPrint: {e}")
        
        # Fallback to WeasyPrint
        if WEASYPRINT_AVAILABLE:
            try:
                html_content = PDFGenerator.generate_voucher_html(
                    vouchers, hotspot_login_url,
                    include_print_button=False,
                    template=template,
                    branding=branding
                )
                return PDFGenerator.generate_pdf_weasyprint(html_content)
            except Exception as e:
                logger.error(f"WeasyPrint also failed: {e}")
                raise
        
        raise Exception("No PDF generation library available")
