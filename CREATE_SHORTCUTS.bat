@echo off
REM ============================================
REM Create Desktop Shortcuts
REM ============================================

title Creating Desktop Shortcuts

echo.
echo Creating desktop shortcuts...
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

echo.
echo Desktop shortcuts created successfully!
echo.
echo You can now use:
echo   - Start Hotspot Manager
echo   - Stop Hotspot Manager
echo.
pause
