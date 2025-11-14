# 🚀 MikroTik Hotspot Manager - Simple Installation Guide

## For Non-Technical Users

---

## 📋 What You Need

Before starting, make sure you have:

- ✅ Windows computer
- ✅ Internet connection (for installation only)
- ✅ MikroTik router IP address (e.g., 192.168.88.1)
- ✅ Router username (usually "admin")
- ✅ Router password

---

## 🎯 One-Click Installation (Recommended)

### Step 1: Download

Download the application folder to your computer.

### Step 2: Install

1. Open the application folder
2. **Double-click: `INSTALL_ONE_CLICK.bat`**
3. Wait for installation (2-5 minutes)

That's it! The installer will:
- ✅ Check Python
- ✅ Install packages
- ✅ Set up configuration
- ✅ Create desktop shortcuts
- ✅ Test everything

### Step 3: Configure

The setup wizard will ask you:

```
Router IP address [192.168.88.1]: 
```
**Type your router IP and press Enter**

```
API port [8728]: 
```
**Just press Enter (use default)**

```
Admin username [admin]: 
```
**Type your username and press Enter**

```
Admin password: 
```
**Type your password and press Enter**

```
Use SSL for API connection? (y/N): 
```
**Just press Enter (no SSL)**

```
Enable web interface authentication? (y/N): 
```
**Just press Enter (no web auth)**

```
Enable rate limiting? (Y/n): 
```
**Just press Enter (yes, enable it)**

```
Is this a production environment? (y/N): 
```
**Type 'n' and press Enter (development)**

### Step 4: Done!

You'll see:
```
✅ INSTALLATION COMPLETE!

Desktop shortcuts created:
  - Start Hotspot Manager
  - Stop Hotspot Manager
```

---

## 🎮 How to Use

### Starting the Application

1. **Double-click** "Start Hotspot Manager" on your desktop
2. Wait 3 seconds
3. Your browser opens automatically
4. You'll see a message: "Started Successfully"

### Using the Application

The browser will open to: `http://localhost:5000`

You can now:
- Create WiFi vouchers
- Manage users
- Track revenue
- Print vouchers
- View reports

### Stopping the Application

1. **Double-click** "Stop Hotspot Manager" on your desktop
2. You'll see: "Stopped successfully"

---

## 🔧 Manual Installation (If One-Click Fails)

### Step 1: Install Python

1. Go to: https://www.python.org/downloads/
2. Download Python 3.8 or higher
3. Run the installer
4. ⚠️ **IMPORTANT**: Check "Add Python to PATH"
5. Click "Install Now"
6. Wait for installation
7. Click "Close"

### Step 2: Install Packages

1. Open the application folder
2. **Double-click**: `INSTALL.bat`
3. Wait for packages to install (2-3 minutes)
4. You'll see: "Installation complete!"

### Step 3: Configure

1. **Double-click**: `setup_secure.py`
2. Follow the prompts (same as above)
3. Configuration saved!

### Step 4: Create Shortcuts

1. **Double-click**: `CREATE_SHORTCUTS.bat`
2. Shortcuts created on desktop!

---

## 📱 Accessing from Other Devices

### From Another Computer

1. Find your computer's IP address:
   - Press `Windows + R`
   - Type: `cmd`
   - Type: `ipconfig`
   - Look for "IPv4 Address" (e.g., 192.168.1.100)

2. On the other computer, open browser:
   - Go to: `http://YOUR-COMPUTER-IP:5000`
   - Example: `http://192.168.1.100:5000`

### From Your Phone

1. Connect phone to same WiFi network
2. Open browser on phone
3. Go to: `http://YOUR-COMPUTER-IP:5000`
4. Use the application!

---

## ❓ Troubleshooting

### Problem: "Python is not installed"

**Solution:**
1. Install Python from: https://www.python.org/downloads/
2. Make sure to check "Add Python to PATH"
3. Restart your computer
4. Run `INSTALL_ONE_CLICK.bat` again

### Problem: "Application won't start"

**Solution:**
1. Double-click "Stop Hotspot Manager"
2. Wait 5 seconds
3. Double-click "Start Hotspot Manager" again

### Problem: "Can't connect to router"

**Solution:**
1. Check router is turned on
2. Check router IP address (try pinging it)
3. Check username and password
4. Run `setup_secure.py` to reconfigure

### Problem: "Browser doesn't open"

**Solution:**
1. Open your browser manually
2. Go to: `http://localhost:5000`

### Problem: "Port 5000 already in use"

**Solution:**
1. Stop other applications using port 5000
2. Or edit `.env` file and change `SERVER_PORT=5000` to `SERVER_PORT=5001`
3. Restart the application

---

## 📂 Important Files

### DO NOT DELETE:
- ✅ `.env` - Your secure credentials
- ✅ `app.py` - Main application
- ✅ `app/` folder - Application code
- ✅ `static/` folder - Web interface
- ✅ `templates/` folder - Web pages
- ✅ `requirements.txt` - Package list

### SAFE TO DELETE:
- ✅ `config.json.backup` - Old backup
- ✅ `*.md` files - Documentation (keep for reference)
- ✅ `test_*.py` - Test files

### NEVER SHARE:
- ⚠️ `.env` file - Contains your passwords!

---

## 🔒 Security Tips

1. **Keep .env file private** - Never share it
2. **Use strong passwords** - Mix letters, numbers, symbols
3. **Backup regularly** - Copy the folder weekly
4. **Update passwords** - Change them every 3 months
5. **Use HTTPS in production** - For public access

---

## 💡 Tips for Best Experience

### Browser Recommendations:
- ✅ Google Chrome (recommended)
- ✅ Microsoft Edge (recommended)
- ✅ Firefox
- ⚠️ Internet Explorer (not recommended)

### Performance Tips:
- Close unused browser tabs
- Restart application daily
- Keep Windows updated
- Use SSD if possible

### Backup Strategy:
1. Copy entire folder weekly
2. Store backup on external drive
3. Test backup by restoring it
4. Keep 3 recent backups

---

## 📞 Getting Help

### Documentation:
- `QUICK_START_GUIDE.txt` - Quick reference
- `README.md` - Full documentation
- `SECURITY.md` - Security guide
- `HOW_TO_INSTALL.txt` - Installation help

### Contact:
- **Email**: justinkulang@gmail.com
- **Phone**: +211 923 616 820

### Before Contacting Support:
1. Check this guide
2. Check error messages
3. Try restarting the application
4. Check your internet connection
5. Check router connection

---

## 🎓 Video Tutorials (Coming Soon)

We're creating video tutorials for:
- Installation walkthrough
- Creating your first voucher
- Managing users
- Tracking revenue
- Printing vouchers
- Troubleshooting

Check our website for updates!

---

## ✅ Installation Checklist

Use this checklist to track your progress:

- [ ] Downloaded application folder
- [ ] Ran `INSTALL_ONE_CLICK.bat`
- [ ] Completed setup wizard
- [ ] Desktop shortcuts created
- [ ] Started application successfully
- [ ] Browser opened automatically
- [ ] Connected to MikroTik router
- [ ] Created test voucher
- [ ] Printed test voucher
- [ ] Stopped application successfully

---

## 🎉 You're Ready!

Congratulations! Your MikroTik Hotspot Manager is installed and ready to use.

**Next Steps:**
1. Double-click "Start Hotspot Manager"
2. Create your first voucher
3. Print and test it
4. Start managing your hotspot!

**Need help?** Check `QUICK_START_GUIDE.txt` for common tasks.

---

**Version**: 2.0  
**Date**: November 13, 2024  
**Made with ❤️ by The IT Dad**

