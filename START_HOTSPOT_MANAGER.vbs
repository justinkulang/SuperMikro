' ============================================
' MikroTik Hotspot Manager - Silent Launcher
' Starts the application without showing CMD window
' ============================================

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
strScriptPath = objFSO.GetParentFolderName(WScript.ScriptFullName)

' Change to the application directory
objShell.CurrentDirectory = strScriptPath

' Check if already running
Set objWMIService = GetObject("winmgmts:\\.\root\cimv2")
Set colProcesses = objWMIService.ExecQuery("Select * from Win32_Process Where Name = 'python.exe'")

For Each objProcess in colProcesses
    If InStr(objProcess.CommandLine, "app.py") > 0 Then
        MsgBox "MikroTik Hotspot Manager is already running!" & vbCrLf & vbCrLf & _
               "Check your browser at: http://localhost:5000", vbInformation, "Already Running"
        
        ' Open browser
        objShell.Run "http://localhost:5000", 1, False
        WScript.Quit
    End If
Next

' Start the application (hidden)
objShell.Run "python app.py", 0, False

' Wait a moment for the server to start
WScript.Sleep 3000

' Open browser
objShell.Run "http://localhost:5000", 1, False

' Show success message
MsgBox "MikroTik Hotspot Manager started successfully!" & vbCrLf & vbCrLf & _
       "Your browser should open automatically." & vbCrLf & _
       "If not, go to: http://localhost:5000" & vbCrLf & vbCrLf & _
       "To stop the application, use 'Stop Hotspot Manager' shortcut.", _
       vbInformation, "Started Successfully"
