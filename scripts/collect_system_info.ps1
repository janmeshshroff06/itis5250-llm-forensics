<#
.SYNOPSIS
  Record OS, hardware and software versions for the Preparation section.
.DESCRIPTION
  Run inside each test VM after setup (and on the examiner machine).
  Prints a plain-text report; save it with -OutFile into the repo's logs\ folder.
  Read-only: it changes nothing on the system.
.EXAMPLE
  .\collect_system_info.ps1 -Label CG-VM -OutFile \\VBoxSvr\staging\system_info_CG-VM.txt
#>
param(
    [string]$Label = $env:COMPUTERNAME,
    [string]$OutFile
)

function Get-AppVersion([string]$Path) {
    if (Test-Path $Path) { (Get-Item $Path).VersionInfo.ProductVersion } else { 'not installed' }
}

function Get-CommandOutput([string]$Exe, [string[]]$CmdArgs) {
    $cmd = Get-Command $Exe -ErrorAction SilentlyContinue
    if (-not $cmd) { return 'not installed' }
    try { ((& $cmd.Source @CmdArgs) 2>$null | Out-String).Trim() } catch { 'error running ' + $Exe }
}

$os  = Get-CimInstance Win32_OperatingSystem
$cs  = Get-CimInstance Win32_ComputerSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$cv  = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$tz  = Get-TimeZone

$chrome = Get-AppVersion "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
if ($chrome -eq 'not installed') { $chrome = Get-AppVersion "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe" }

$lines = @(
    "System information: $Label",
    "Collected (local): $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  Time zone: $($tz.Id) (UTC offset $($tz.BaseUtcOffset))",
    "",
    "OS: $($os.Caption) version $($os.Version) build $($cv.CurrentBuild).$($cv.UBR) ($($cv.DisplayVersion))",
    "Computer: $($cs.Manufacturer) $($cs.Model)",
    "CPU: $($cpu.Name)  cores $($cpu.NumberOfCores)  logical $($cpu.NumberOfLogicalProcessors)",
    "RAM: $([math]::Round($cs.TotalPhysicalMemory / 1GB, 1)) GB",
    "C: size $([math]::Round($disk.Size / 1GB)) GB  free $([math]::Round($disk.FreeSpace / 1GB)) GB  file system $($disk.FileSystem)",
    "",
    "Google Chrome: $chrome",
    "Ollama: $(Get-CommandOutput 'ollama' @('--version'))",
    "Ollama models:",
    (Get-CommandOutput 'ollama' @('list')),
    "Python: $(Get-CommandOutput 'python' @('--version'))",
    "Open WebUI (pip): $((Get-CommandOutput 'pip' @('show','open-webui')) -split "`n" | Where-Object { $_ -match '^Version' })",
    "Docker: $(Get-CommandOutput 'docker' @('--version'))",
    "WSL: $((Get-CommandOutput 'wsl' @('--version')) -replace "`0", '')",
    "DATA_DIR (Open WebUI): $([Environment]::GetEnvironmentVariable('DATA_DIR', 'User'))",
    "",
    "Forensic tools (examiner machine):",
    "FTK Imager: $(Get-AppVersion "$env:ProgramFiles\AccessData\FTK Imager\FTK Imager.exe")",
    "FTK Imager (Exterro): $(Get-AppVersion "$env:ProgramFiles\Exterro\FTK Imager\FTK Imager.exe")",
    "Autopsy: $((Get-ChildItem "$env:ProgramFiles\Autopsy*" -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name) -join ', ')",
    "DB Browser for SQLite: $(Get-AppVersion "$env:ProgramFiles\DB Browser for SQLite\DB Browser for SQLite.exe")",
    "VirtualBox: $(Get-CommandOutput "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe" @('--version'))",
    "PowerShell: $($PSVersionTable.PSVersion)"
)

$report = $lines -join "`r`n"
if ($OutFile) {
    $report | Out-File -FilePath $OutFile -Encoding utf8
    Write-Host "Saved to $OutFile"
} else {
    $report
}
