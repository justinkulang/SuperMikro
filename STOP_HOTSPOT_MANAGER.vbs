' ============================================
' MikroTik Hotspot Manager - Stop Script
' Stops the application gracefully
' ============================================

Set objWMIService = GetObject("winmgmts:\\.\root\cimv2")
Set colProcesses = objWMIService.ExecQuery("Select * from Win32_Process Where Name = 'python.exe'")

Dim foundProcess
foundProcess = False

For Each objProcess in colProcesses
    If InStr(objProcess.CommandLine, "app.py") > 0 Then
        objProcess.Terminate()
        foundProcess = True
    End If
Next

If foundProcess Then
    MsgBox "MikroTik Hotspot Manager stopped successfully!", vbInformation, "Stopped"
Else
    MsgBox "MikroTik Hotspot Manager is not running.", vbInformation, "Not Running"
End If
