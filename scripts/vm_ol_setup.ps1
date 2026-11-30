# ITIS 5250: one-time local-LLM stack for OL-base. Paste into an ADMIN PowerShell
# inside OL-base AFTER scripts/vm_baseline_setup.ps1, before the "baseline" snapshot.
# Official sources only. Contains no trial material.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # Invoke-WebRequest is very slow with the progress bar
$d = "$env:TEMP\olsetup"; New-Item -ItemType Directory -Force $d | Out-Null

'=== Ollama (installer includes the native ARM64 build) ==='
Invoke-WebRequest 'https://ollama.com/download/OllamaSetup.exe' -OutFile "$d\OllamaSetup.exe"
Get-FileHash "$d\OllamaSetup.exe" -Algorithm SHA256 | Format-List Algorithm, Hash
Start-Process "$d\OllamaSetup.exe" -ArgumentList '/VERYSILENT', '/NORESTART', '/SUPPRESSMSGBOXES' -Wait
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
& $ollama --version

'=== Python 3.11 x64 (runs under Windows x64 emulation; Open WebUI deps have x64 wheels) ==='
Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile "$d\python-3.11.9-amd64.exe"
Get-FileHash "$d\python-3.11.9-amd64.exe" -Algorithm SHA256 | Format-List Algorithm, Hash
Start-Process "$d\python-3.11.9-amd64.exe" -ArgumentList '/quiet', 'InstallAllUsers=1', 'Include_launcher=1', 'PrependPath=1' -Wait
$py = "$env:ProgramFiles\Python311\python.exe"
& $py --version
& $py -c "import platform; print('Python machine:', platform.machine())"

'=== Open WebUI with a fixed data folder ==='
New-Item -ItemType Directory -Force 'C:\OpenWebUI\data' | Out-Null
setx DATA_DIR 'C:\OpenWebUI\data' /M | Out-Null
$env:DATA_DIR = 'C:\OpenWebUI\data'
& $py -m pip install --upgrade pip
& $py -m pip install open-webui
& $py -m pip show open-webui | Select-String '^(Name|Version):'

'=== Open WebUI 0.13.5 Windows bug: it creates temp dirs under /tmp (= C:\tmp) ==='
New-Item -ItemType Directory -Force 'C:\tmp' | Out-Null

'=== Same start-up every trial: one Startup script for Ollama + Open WebUI ==='
$s = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup"
Remove-Item "$s\Ollama.lnk" -ErrorAction SilentlyContinue   # tray app shows a welcome window
# cd: Open WebUI keeps its token-signing key (.webui_secret_key) in the folder it
#     starts from; without a fixed folder each start made a new key and logged out.
# WEBUI_AUTH=False: single-user mode, no sign-in at all (only allowed on a fresh
#     data folder, i.e. before any account exists).
Set-Content "$s\itis5250-ol-stack.cmd" -Encoding ASCII -Value @'
@echo off
cd /d "%USERPROFILE%"
start "Ollama" /min "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
set DATA_DIR=C:\OpenWebUI\data
set WEBUI_AUTH=False
start "Open WebUI" /min "C:\Program Files\Python311\Scripts\open-webui.exe" serve
'@
Get-ChildItem $s | Select-Object Name

'=== Clean up installers so they are not part of every trial image ==='
Remove-Item $d -Recurse -Force
'Done. Next (in a NEW terminal): ollama pull llama3.2:3b, then open-webui serve'
