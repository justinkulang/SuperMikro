' ========================================
' Start Hotspot Manager with System Tray Icon
' ========================================

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
strScriptPath = objFSO.GetParentFolderName(WScript.ScriptFullName)
objShell.CurrentDirectory = strScriptPath

' Check if pystray is installed
Set objExec = objShell.Exec("python -c ""import pystray""")
Do While objExec.Status = 0
    WScript.Sleep 100
Loop

If objExec.ExitCode = 0 Then
    ' pystray is available, use tray app
    objShell.Run "pythonw tray_app.py", 0, False
Else
    ' pystray not available, use simple launcher
    objShell.Run "python app.py", 0, False
    WScript.Sleep 3000
    objShell.Run "http://localhost:5000", 1, False
End If
