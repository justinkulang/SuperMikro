"""
Quick fix script to add timeout and optimization settings
Run this to patch the app.py file with timeout fixes
"""

import re

def add_timeout_fixes():
    """Add timeout and optimization fixes to app.py"""
    
    print("🔧 Applying PDF timeout fixes...")
    
    # Read app.py
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if fixes already applied
    if 'SEND_FILE_MAX_AGE_DEFAULT' in content:
        print("✓ Timeout fixes already applied!")
        return
    
    # Find where to insert the fixes (after app = Flask(__name__))
    flask_app_pattern = r'(app = Flask\(__name__\).*?CORS\(app\))'
    
    timeout_config = '''
# Timeout and file handling configuration
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# Increase timeout for long operations
import socket
socket.setdefaulttimeout(300)  # 5 minutes
'''
    
    # Insert the configuration
    content = re.sub(
        flask_app_pattern,
        r'\1\n' + timeout_config,
        content,
        flags=re.DOTALL
    )
    
    # Write back
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Timeout fixes applied successfully!")
    print("\nChanges made:")
    print("  • Added SEND_FILE_MAX_AGE_DEFAULT = 0")
    print("  • Set MAX_CONTENT_LENGTH to 50MB")
    print("  • Increased socket timeout to 300 seconds")
    print("\nPlease restart the application for changes to take effect.")

if __name__ == '__main__':
    try:
        add_timeout_fixes()
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nManual fix required. Please add these lines after 'app = Flask(__name__)':")
        print("""
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
import socket
socket.setdefaulttimeout(300)
""")
