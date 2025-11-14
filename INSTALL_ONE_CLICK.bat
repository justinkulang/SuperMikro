@echo off
REM ============================================
REM MikroTik Hotspot Manager - One-Click Installer
REM For Non-Technical Users
REM ============================================

title MikroTik Hotspot Manager - Installation

color 0A
cls

echo.
echo ============================================================
echo.
echo          MikroTik Hotspot Manager
echo          One-Click Installation
echo.
echo ============================================================
echo.
echo This installer will:
echo   1. Check Python installation
echo   2. Install required packages
echo   3. Set up secure configuration
echo   4. Create desktop shortcuts
echo   5. Test the installation
echo.
echo Please wait while we set everything up...
echo.
echo ============================================================
echo.

REM Check if Python is installed
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo.
    echo ERROR: Python is not installed!
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)

python --version
echo Python is installed! [OK]
echo.

REM Install required packages
echo [2/5] Installing required packages...
echo This may take a few minutes...
echo.

python -m pip install --upgrade pip --quiet
if errorlevel 1 (
    echo Warning: Could not upgrade pip, continuing anyway...
)

python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    color 0C
    echo.
    echo ERROR: Failed to install required packages!
    echo.
    echo Please check your internet connection and try again.
    echo.
    pause
    exit /b 1
)

echo All packages installed successfully! [OK]
echo.

REM Set up secure configuration
echo [3/5] Setting up secure configuration...
echo.

REM Check if .env already exists
if exist .env (
    echo Configuration file already exists.
    echo Skipping setup...
) else (
    echo Running setup wizard...
    python setup_secure.py
    if errorlevel 1 (
        echo.
        echo Setup wizard encountered an issue.
        echo You can run it manually later: python setup_secure.py
        echo.
    )
)

echo Configuration setup complete! [OK]
echo.

REM Create desktop shortcuts
echo [4/5] Creating desktop shortcuts...
echo.

REM Create Start shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > CreateShortcut.vbs
echo sLinkFile = oWS.SpecialFolders("Desktop") ^& "\Start Hotspot Manager.lnk" >> CreateShortcut.vbs
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> CreateShortcut.vbs
echo oLink.TargetPath = "%CD%\START_HOTSPOT_MANAGER.vbs" >> CreateShortcut.vbs
echo oLink.WorkingDirectory = "%CD%" >> CreateShortcut.vbs
echo oLink.Description = "Start MikroTik Hotspot Manager" >> CreateShortcut.vbs
echo oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,13" >> CreateShortcut.vbs
echo oLink.Save >> CreateShortcut.vbs

REM Create Stop shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > CreateShortcut2.vbs
echo sLinkFile = oWS.SpecialFolders("Desktop") ^& "\Stop Hotspot Manager.lnk" >> CreateShortcut2.vbs
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> CreateShortcut2.vbs
echo oLink.TargetPath = "%CD%\STOP_HOTSPOT_MANAGER.vbs" >> CreateShortcut2.vbs
echo oLink.WorkingDirectory = "%CD%" >> CreateShortcut2.vbs
echo oLink.Description = "Stop MikroTik Hotspot Manager" >> CreateShortcut2.vbs
echo oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,27" >> CreateShortcut2.vbs
echo oLink.Save >> CreateShortcut2.vbs

cscript //nologo CreateShortcut.vbs
cscript //nologo CreateShortcut2.vbs
del CreateShortcut.vbs
del CreateShortcut2.vbs

echo Desktop shortcuts created! [OK]
echo.

REM Test installation
echo [5/5] Testing installation...
echo.

python -c "from app.config import SecureConfigLoader; print('Configuration system: OK')"
if errorlevel 1 (
    color 0E
    echo.
    echo WARNING: Configuration test failed!
    echo The application may not work correctly.
    echo.
) else (
    echo Installation test passed! [OK]
    echo.
)

REM Success message
color 0A
cls
echo.
echo ============================================================
echo.
echo          INSTALLATION COMPLETE!
echo.
echo ============================================================
echo.
echo Your MikroTik Hotspot Manager is ready to use!
echo.
echo Desktop shortcuts created:
echo   - Start Hotspot Manager
echo   - Stop Hotspot Manager
echo.
echo ============================================================
echo.
echo NEXT STEPS:
echo.
echo 1. Double-click "Start Hotspot Manager" on your desktop
echo 2. Your browser will open automatically
echo 3. Enter your MikroTik router credentials
echo 4. Start managing your hotspot!
echo.
echo ============================================================
echo.
echo IMPORTANT NOTES:
echo.
echo - Your credentials are stored securely in .env file
echo - Never share your .env file with anyone
echo - Keep this folder safe and backed up
echo.
echo ============================================================
echo.
echo Need help? Check these files:
echo   - README.md - Full documentation
echo   - SECURITY.md - Security guide
echo   - HOW_TO_INSTALL.txt - Installation help
echo.
echo Email: justinkulang@gmail.com
echo Phone: +211 923 616 820
echo.
echo ============================================================
echo.
echo Press any key to start the application now...
pause >nul

REM Start the application
echo.
echo Starting MikroTik Hotspot Manager...
echo.
start "" "%CD%\START_HOTSPOT_MANAGER.vbs"

echo.
echo Application started!
echo Check your browser at: http://localhost:5000
echo.
echo You can close this window now.
echo.
timeout /t 5
exit
