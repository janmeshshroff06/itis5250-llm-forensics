# ITIS 5250: one-time baseline configuration for a test VM (CG-base / OL-base).
# Paste into an ADMIN PowerShell inside the VM before taking the "baseline" snapshot.
# It contains no trial material. Output is the before/after evidence for the report.
$ErrorActionPreference = 'Continue'

'=== BEFORE: encryption ==='
manage-bde -status C:

'=== BitLocker / device encryption OFF ==='
$v = Get-BitLockerVolume -MountPoint C:
if ($v.VolumeStatus -ne 'FullyDecrypted') { Disable-BitLocker -MountPoint C: | Out-Null; 'Decryption started' } else { 'Already fully decrypted' }
reg add HKLM\SYSTEM\CurrentControlSet\Control\BitLocker /v PreventDeviceEncryption /t REG_DWORD /d 1 /f

'=== Windows Search indexing OFF ==='
Stop-Service WSearch -Force -ErrorAction SilentlyContinue
Set-Service WSearch -StartupType Disabled

'=== OneDrive OFF ==='
Stop-Process -Name OneDrive -Force -ErrorAction SilentlyContinue
$od = @(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\OneDrive\*\OneDriveSetup.exe", "$env:SystemRoot\System32\OneDriveSetup.exe" -ErrorAction SilentlyContinue) | Select-Object -First 1
if ($od) { Start-Process $od.FullName -ArgumentList '/uninstall' -Wait; "Uninstalled via $($od.FullName)" } else { 'OneDriveSetup.exe not found' }
reg add HKLM\SOFTWARE\Policies\Microsoft\Windows\OneDrive /v DisableFileSyncNGSC /t REG_DWORD /d 1 /f

'=== Offline Files OFF ==='
reg add HKLM\SYSTEM\CurrentControlSet\Services\CscService /v Start /t REG_DWORD /d 4 /f
reg add HKLM\SYSTEM\CurrentControlSet\Services\CSC /v Start /t REG_DWORD /d 4 /f

'=== Time zone = host (Eastern), so VM and reply-log timestamps agree ==='
Set-TimeZone -Id 'Eastern Standard Time'

'=== AFTER ==='
Get-TimeZone | Select-Object Id; Get-Date
manage-bde -status C: | Select-String 'Conversion Status|Percentage Encrypted|Protection Status'
Get-Service WSearch | Format-Table Name, Status, StartType -AutoSize
'OneDrive running: ' + [bool](Get-Process OneDrive -ErrorAction SilentlyContinue)
'CscService Start = ' + (Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Services\CscService).Start + ' (4 = disabled, takes effect after reboot)'
