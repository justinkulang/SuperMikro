# 🔧 PDF Generation & Timeout Fix

## Issues Identified:
1. PDF generation takes too long
2. Connection drops/shows offline after PDF download

## Solutions:

### Fix 1: Increase Flask Timeout
Add timeout configuration to prevent disconnection during long operations.

### Fix 2: Optimize PDF Generation
- Use streaming response for large PDFs
- Add progress indicators
- Optimize WeasyPrint settings

### Fix 3: Keep-Alive Connection
Ensure the connection stays alive during PDF generation.

## Implementation:

### 1. Update Flask Configuration
```python
# In app.py, add these settings
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max
```

### 2. Add Timeout to Routes
```python
# For PDF generation routes
@app.route('/api/vouchers/export-pdf', methods=['POST'])
def export_pdf():
    # Add timeout handling
    import signal
    signal.alarm(300)  # 5 minutes timeout
```

### 3. Use Streaming Response
```python
from flask import Response, stream_with_context

def generate_pdf_stream():
    # Generate PDF in chunks
    yield pdf_data

return Response(stream_with_context(generate_pdf_stream()),
                mimetype='application/pdf')
```

### 4. Optimize WeasyPrint
```python
# Use faster rendering options
from weasyprint import HTML, CSS
html = HTML(string=html_content)
pdf = html.write_pdf(
    optimize_size=('fonts', 'images'),  # Optimize
    uncompressed_pdf=False  # Compress
)
```

## Quick Fix (Immediate):

Add these lines to your .env file:
```
FLASK_TIMEOUT=300
PDF_GENERATION_TIMEOUT=180
```

## Testing:
1. Generate PDF with many vouchers (100+)
2. Monitor connection status
3. Verify PDF downloads successfully
4. Check no disconnection occurs
