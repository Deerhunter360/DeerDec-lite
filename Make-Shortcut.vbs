' Creates a DeerDec shortcut on your Desktop with the DeerDec icon.  Double-click this once.
Dim sh, fso, here, lnk
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
Set lnk = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\DeerDec.lnk")
lnk.TargetPath = "wscript.exe"
lnk.Arguments = """" & here & "\DeerDec.vbs"""
lnk.WorkingDirectory = here
lnk.IconLocation = here & "\assets\icon.ico"
lnk.Description = "DeerDec"
lnk.Save
MsgBox "DeerDec shortcut created on your Desktop.", 64, "DeerDec"
