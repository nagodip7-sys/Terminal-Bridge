Unicode true
!include "MUI2.nsh"
!define APPNAME "AI Terminal Bridge"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI-Terminal-Bridge"

Name "${APPNAME}"
OutFile "${OUTDIR}\AI-Terminal-Bridge-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AI-Terminal-Bridge"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION OpenExtFolder
!define MUI_FINISHPAGE_RUN_TEXT "Extension setup wizard chalao (Brave mein extension jodne ke liye)"
Function OpenExtFolder
  Exec 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\extension-setup.ps1"'
FunctionEnd
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Install"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${BUNDLE}\*.*"
  File "${PATHTOOL}"
  File "${__FILEDIR__}\extension-setup.ps1"

  nsExec::ExecToLog 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\pathtool.ps1" -Action Add -Dir "$INSTDIR"'
  Pop $0
  System::Call 'user32::SendMessageTimeoutW(p 0xffff, i 0x1A, p 0, t "Environment", i 0, i 5000, *p .r0)'

  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortCut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\bridge.cmd" "" "$INSTDIR\AI-Terminal-Bridge.exe" 0
  CreateShortCut "$SMPROGRAMS\${APPNAME}\${APPNAME} - Extension folder.lnk" "$INSTDIR\bridge-ext"
  CreateShortCut "$SMPROGRAMS\${APPNAME}\${APPNAME} - Extension Setup.lnk" "powershell.exe" '-NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\extension-setup.ps1"'

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "Oviora"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\AI-Terminal-Bridge.exe"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  nsExec::ExecToLog 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\pathtool.ps1" -Action Remove -Dir "$INSTDIR"'
  Pop $0
  System::Call 'user32::SendMessageTimeoutW(p 0xffff, i 0x1A, p 0, t "Environment", i 0, i 5000, *p .r0)'

  RMDir /r "$SMPROGRAMS\${APPNAME}"
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "${UNKEY}"
SectionEnd
