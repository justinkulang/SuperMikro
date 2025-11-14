@echo off
REM ========================================
REM Mikrotik Hotspot Manager - Easy Installer
REM One-Click Installation for Windows
REM ========================================

color 0A
title Mikrotik Hotspot Manager - Installer

echo.
echo ========================================
echo   MIKROTIK HOTSPOT MANAGER v2.0
echo   Easy Installation Wizard
echo ========================================
echo.
echo This will install everything you need!
echo.
pause

REM Check if Python is installed
echo.
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Python is not installed!
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)
echo [OK] Python is installed!

REM Check pip
echo.
echo [2/5] Checking pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not available!
    echo Installing pip...
    python -m ensurepip --default-pip
)
echo [OK] pip is ready!

REM Upgrade pip
echo.
echo [3/5] Upgrading pip...
python -m pip install --upgrade pip --quiet

REM Install dependencies
echo.
echo [4/5] Installing required packages...
echo This may take a few minutes...
echo.
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo.
    echo [WARNING] Some packages failed to install.
    echo Trying alternative installation...
    python -m pip install Flask==2.3.3 --quiet
    python -m pip install librouteros==3.2.0 --quiet
    python -m pip install Flask-Babel==4.0.0 --quiet
    python -m pip install Flask-CORS==4.0.0 --quiet
    python -m pip install qrcode[pil]==7.4.2 --quiet
    python -m pip install reportlab==4.0.7 --quiet
    echo.
    echo [NOTE] WeasyPrint skipped (optional for PDF generation)
)
echo [OK] Packages installed!

REM Create desktop shortcut
echo.
echo [5/5] Creating desktop shortcut...
call CREATE_SHORTCUT.bat
echo [OK] Shortcut created!

REM Create config file if not exists
if not exist "config.json" (
    echo.
    echo Creating default configuration...
    (
        echo {
        echo     "mikrotik": {
        echo         "host": "192.168.88.1",
        echo         "port": 8728,
        echo         "username": "admin",
        echo         "password": "",
        echo         "use_ssl": false,
        echo         "hotspot_login_url": "http://hotspot.setup/login"
        echo     },
        echo     "server": {
        echo         "host": "0.0.0.0",
        echo         "port": 5000,
        echo         "debug": false
        echo     }
        echo }
    ) > config.json
    echo [OK] Configuration created!
)

echo.
echo ========================================
echo   INSTALLATION COMPLETE!
echo ========================================
echo.
echo The Hotspot Manager is now installed!
echo.
echo To start the application:
echo   1. Double-click "START_HOTSPOT_MANAGER.bat"
echo   2. Or use the desktop shortcut
echo.
echo The application will open in your browser at:
echo   http://localhost:5000
echo.
echo ========================================
echo.
echo Would you like to start it now? (Y/N)
set /p start="Enter your choice: "

if /i "%start%"=="Y" (
    echo.
    echo Starting Hotspot Manager...
    start "" "START_HOTSPOT_MANAGER.bat"
    timeout /t 3 >nul
    start "" "http://localhost:5000"
) else (
    echo.
    echo You can start it later using the desktop shortcut!
)

echo.
echo Press any key to exit...
pause >nul
