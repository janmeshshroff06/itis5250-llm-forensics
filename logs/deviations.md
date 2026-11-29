# Deviations

One line per deviation: trial ID, what differed from docs/run_sheet.md, why, who.

- ALL (platform): trials run on UTM 5.0.9 (QEMU backend) on an Apple M5 Mac with Windows 11 ARM64 instead of VirtualBox/x64; see docs/run_sheet_utm.md "Platform differences". Install ISO: Windows11_Client_arm64_en-us_26300_9457.iso (Microsoft, Windows 11 2026 Update 26H2), SHA-256 8992f2d2cfd2fa647e579e9eb31fc21f34da8333c29b6170fde17d2ed6623e9c, matches Microsoft's published hash. Janmesh.
- OL (setup): OL-base was cloned from CG-base before CG-base's ChatGPT login (same Windows 11 26100 install, same baseline script), then Chrome's profile was deleted so no chatgpt.com data carried over. Open WebUI 0.13.5 crashed on Windows at startup (open_webui/utils/machines/managed.py calls tempfile.mkdtemp(dir='/tmp'), i.e. C:\tmp, which does not exist); workaround: created C:\tmp. Open WebUI may write temporary folders there, so include C:\tmp in exports. Windows Firewall prompt for Python cancelled (Open WebUI used only via localhost). Janmesh.
