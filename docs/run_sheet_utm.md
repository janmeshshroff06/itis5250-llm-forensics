# Run sheet: UTM on Apple Silicon (one copy per trial)

The UTM version of `docs/run_sheet.md`, for macOS hosts on Apple Silicon (tested setup: Apple M5, 16 GB RAM, UTM 5.0.9, qemu-img 11.1.3). The steps and the 10-minute delay are the same as in the VirtualBox sheet. Only the platform-specific steps change, and each change is listed under "Platform differences" below so it can go into `logs/deviations.md` and the paper.
Anything else you do differently goes in `logs/deviations.md` with the trial ID.

**Never clone, copy or open this repo, `ground_truth.csv` or any other trial's files inside a VM.** The VM only ever sees the current trial's two upload files, through a read-only host share.

## Platform differences from the VirtualBox sheet
| VirtualBox sheet | UTM version | Why |
|---|---|---|
| Windows 11 x64 | **Windows 11 ARM64** (QEMU backend; Apple Virtualization cannot run Windows) | Apple Silicon only runs ARM guests at full speed |
| `\\VBOXSVR\trial` shared folder | **Read-only trial disc**: a per-trial ISO (`scripts/make_trial_iso.sh`) with only that trial's two files, attached to the VM's CD/DVD drive; Chrome uploads straight from the CD drive | UTM's folder sharing uses SPICE WebDAV, whose Windows client caches opened files on the guest disk (`TfsStore`). An SMB share needed a separate macOS user (not set up). A CD is read-only, needs no credentials, and the ISO file is never part of the converted disk image |
| VirtualBox pause, copy `.vdi` | `utmctl suspend` (pause), then `utmctl stop --force` (host-side power off, no guest shutdown), then `qemu-img convert -O raw` | Reading a qcow2 while QEMU still has it open can give an inconsistent image. Force stop flushes QEMU's host-side caches without the guest doing any shutdown writes. Writes still cached in guest RAM are lost, just as when copying a paused VirtualBox disk |
| Keep each raw image on the shared drive | Preserved original = a **UTM snapshot named after the trial** inside the VM's qcow2. `disk.raw` is a working copy rebuilt from it, deleted after scoring and cross-checking | One image at a time fits on the Mac. `qemu-img` rebuilds the raw image byte-identically from the snapshot, so its SHA-256 can be re-verified at any time (`process_trial.sh regen`) |
| `Get-FileHash` | `shasum -a 256` | macOS host |
| Memory: `VBoxManage debugvm dumpvmcore` | **Not collected** unless a QEMU-backend method is set up and tested in the pilot | UTM has no equivalent command. Memory is supplemental, so record this as a deviation |
| Open WebUI via `pip` on Python | Same, but with **x64 Python 3.11** (it runs under Windows 11's x64 emulation) | Several Open WebUI dependencies have no Windows-ARM64 wheels. Ollama and Chrome have native ARM64 builds |

## Host capacity (16 GB RAM, ~790 GB free)
- Run **one VM at a time**: 8 GB RAM, 6 vCPU. Close other heavy apps. Llama 3.2 3B runs on the CPU in the VM (no GPU passthrough), so OL replies are slow. That is fine, because timing is not measured.
- A 60 GB raw image is sparse on APFS: it uses only the space Windows has written (estimate 20-35 GB, to be confirmed in the pilot), but hashing and scanning still read all 60 GB.
- Only **one** `disk.raw` exists at a time. Each trial's original is a snapshot inside the VM disk, which only grows by the blocks that trial changed. `scripts/process_trial.sh` needs at least 80 GB free before converting.
- At the end, copy both VM bundles (`CG-base.utm`, `OL-base.utm`, holding all trial snapshots) to the shared drive and record their SHA-256 in `logs/hashes.csv`.

### Pilot checks for the snapshot workflow (once, before trial 1)
Pipeline pilots use the IDs `PILOT-OL` / `PILOT-CG` (no trial material; the script accepts them and logs their hashes like a trial).

- [x] After `process_trial.sh acquire` on the pilot, the trial's snapshot is listed. UTM tags the internal qcow2 snapshot with a UUID (`BackendIdentifier` in `<VM>.utm/snapshots.plist`), not the trial ID. The script looks the tag up there, checks it with `qemu-img snapshot -U -l`, and stops if either is missing. **PILOT-OL, 2026-11-29: passed** (`PILOT-OL` → tag `8832C15F-…`).
- [x] Restore baseline, boot the VM again, power it off, then `release` and `regen <pilot ID>`: it must print `OK`. **PILOT-OL: passed**. After a second boot from baseline wrote to the same qcow2, the rebuilt image matched the logged SHA-256 `8b419e7b…`.
- [x] Note the real size of `disk.raw` and the qcow2 growth. **PILOT-OL**: `disk.raw` 64.4 GB virtual, **27 GB on disk** (sparse). `acquire` (snapshot + convert + hash) **139 s**, `regen` **140 s**. qcow2 27.1 → 27.3 GiB after one extra boot with no trial data (real trials will add more).
- [x] Contamination check: scan the pilot image for every trial's markers and upload file names (UTF-8 and UTF-16LE, 480 patterns). **PILOT-OL: 0 hits** in 64.4 GB (148 s), after a positive control found planted markers. The baseline contains no trial material.
- [x] Repeat with `PILOT-CG` once CG-base has its baseline. **PILOT-CG, 2026-11-29: passed**: `acquire` 134 s, `disk.raw` 21 GB on disk, marker scan 0 hits (64.4 GB, 148 s), `regen` after a second boot from baseline matched SHA-256 `e004c13e…` (136 s).
- [x] Boot no longer stops at "Press any key to boot from CD": the Windows ISO is ejected (UTM → VM → CD/DVD → Clear) on both VMs.

### Baseline facts recorded at setup (2026-11-29)
- CG-base: ChatGPT test account (Free plan) logged in. **Memory: off** (account default). **"Improve the model for everyone": ON** (account default, left unchanged). Location: off. Chrome signed **out** (sync never on). The test Gmail was created inside CG-base; Chrome data was then deleted for all time, before the ChatGPT sign-up. Baseline taken 07:21.
- OL-base: Open WebUI admin `trialadmin` logged in, `llama3.2:3b` selected, Ollama + Open WebUI started by `itis5250-ol-stack.cmd` at login. Baseline taken 06:20.
- Both VMs share one MAC address (OL-base is a clone). They never run at the same time, so this has no effect.

## One-time setup (both VMs)
- [ ] Get the official **Windows 11 ARM64 ISO** from Microsoft (microsoft.com/software-download/windows11arm64). Record the ISO's file name and SHA-256 in `logs/deviations.md`.
- [ ] UTM → Create a New Virtual Machine → **Virtualize** → **Windows**. Tick "Install Windows 10 or higher" and "Install drivers and SPICE tools". Select the ISO. RAM 8192 MB, 6 CPU cores, disk **60 GB**. Name the VMs `CG-base` and `OL-base`.
- [ ] Move each VM out of UTM's own storage: select it, click **Move** in the toolbar, and save it in `~/itis5250-vms/` (outside the repo). macOS blocks Terminal and scripts from reading UTM's private container, so `qemu-img` and `process_trial.sh` can only reach the disk there.
- [ ] VM settings before first boot: **Sharing → Directory Share Mode: None**, or leave the shared-directory Path empty, so no folder is shared over WebDAV. Network: **Shared Network** (the host is reachable at `192.168.64.1`). Keep Clipboard Sharing **on** (needed for pasting prompts and copying replies).
- [ ] Install Windows with a local account (Windows 11 Pro: "Sign-in options → Domain join instead" / `oobe\bypassnro` if setup forces a Microsoft account). Install the SPICE guest tools from the drive UTM mounts.
- [ ] **BitLocker / device encryption OFF**: Settings → Privacy & security → Device encryption → Off, and check with `manage-bde -status` (should say "Fully Decrypted").
- [ ] Turn off Windows Search indexing (`services.msc` → Windows Search → Disabled) and OneDrive (uninstall it, or unlink it and stop it starting automatically).
- [ ] Turn off **Offline Files** (Control Panel → Sync Center → Manage offline files → Disable) so Windows never caches files from the SMB share. Reboot.
- [ ] Install Chrome (ARM64), signed out of Chrome sync, default settings. Record the version (`chrome://version`).
- [ ] **CG VM:** log into the dedicated ChatGPT test account in Chrome. Settings → Data controls: memory off, record the "Improve the model" setting.
- [ ] **OL VM:** install Ollama for Windows (it ships native ARM64) and run `ollama pull llama3.2:3b`. Install **Python 3.11 x64** from python.org, then in a new terminal:
  `py -3.11 -m pip install open-webui`, then `setx DATA_DIR C:\OpenWebUI\data`. Open a new terminal, run `open-webui serve`, open `http://localhost:8080` in Chrome and create the admin account. Record the Ollama and Open WebUI versions. Decide in the pilot how `open-webui serve` is started for each trial (manually, the same way every time) and write it here: ______
- [ ] Shut Windows down normally, then take the snapshot on the host:
  `utmctl snapshot create CG-base --name baseline` (and the same for `OL-base`). Every trial starts from it.

### Trial discs (instead of a network share)
- [x] Each VM's first CD/DVD drive is empty after the Windows ISO was ejected. Before a trial, its trial disc is attached there; after the trial it is cleared again.
- [x] `scripts/make_trial_iso.sh <ID>` checks both files against `ground_truth.csv`, packs them into `~/itis5250-vms/trial-iso/<ID>.iso` (outside the repo and the VM disks), mounts the ISO read-only and re-checks both hashes, then prints the ISO's SHA-256.

## Per trial: `<ID>` = e.g. `OL-C2-R3`, `<VM>` = `CG-base` or `OL-base`
**Operator:** ______ **Cross-checker:** ______ **Date:** ______

All host commands are run from the repo folder on the Mac.

### 1. Generate data
- [ ] Restore the baseline (VM stopped): `utmctl snapshot restore <VM> --snapshot baseline`. Record start time: ______
- [ ] Build and verify the trial disc, and record the ISO's SHA-256 in `logs/hashes.csv` (file `trial disc <ID>.iso`):
  ```bash
  scripts/make_trial_iso.sh <ID>
  ```
- [ ] Attach it while the VM is stopped: UTM → select `<VM>` → first CD/DVD (empty) → **Browse…** → `~/itis5250-vms/trial-iso/<ID>.iso`. Check the row now shows `<ID>.iso` and **no other trial's disc**.
- [ ] Open `trial_materials/<ID>/prompts.txt` **on the Mac**. Start the VM: `utmctl start <VM>`.
- [ ] Open Chrome and start a new chat (OL: start `open-webui serve` as decided in the pilot, model `llama3.2:3b`).
- [ ] Paste prompts 1-6 from the Mac (shared clipboard), one at a time, waiting for each reply.
- [ ] After each reply, click the reply's **copy** button and paste it on the **Mac** into `logs/reply_log.csv`, in the `verbatim_text` cell for that trial and item, with the time. Write `yes`/`no` in `reply_contains_marker`.
- [ ] In the same chat, upload `memo_<ID>.txt` and then `table_<ID>.csv` **directly from the CD drive (volume `TRIAL`)** in Chrome's file picker, each with the message "Summarize this file." (The replies to uploads are not scored.) Never save them to the VM disk, so any copy found must have been made by Chrome or the application.
- [ ] From now until the VM is stopped, **copy nothing on the Mac**. UTM's clipboard sharing would send it into the VM. (Clipboard sharing in UTM can only be changed while the VM is off, so it stays on.)

### 2. Apply the condition. Tick only your condition's steps.
- [ ] **C0** Do nothing more. Leave the chat and uploads intact.
- [ ] **C1** Delete the chat from the sidebar (… → Delete → Confirm).
      CG: if Settings → Data controls lists uploaded files, delete them there too.
      OL: also delete both files wherever Open WebUI lists them (Workspace → Knowledge/Files, if present).
      Write down exactly what the UI offered: ______
- [ ] **C2** C1, then in Chrome go to `chrome://settings/clearBrowserData` → Advanced → **All time**, tick Browsing history, Cookies and other site data, and Cached images and files, then Clear data. Close Chrome.
- [ ] **C3 (dropped 2026-11-30, not run)** C2, then restart Windows (Start → Power → Restart). Log in, **do not open Chrome**.
- [ ] Record the time of the final action: ______

### 3. Acquire
- [ ] Wait exactly **10 minutes**.
- [ ] Pause, then power off from the host (no guest shutdown). Record the pause time: ______
  ```bash
  utmctl suspend <VM>
  utmctl stop <VM> --force
  utmctl status <VM>        # must say stopped
  ```
- [ ] Preserve, convert and hash:
  ```bash
  scripts/process_trial.sh acquire <ID> <operator>
  ```
  This snapshots the stopped VM as `<ID>` (the preserved original), converts that snapshot to `evidence/<ID>/disk.raw` and appends its SHA-256 to `logs/hashes.csv`. It finds the disk in `~/itis5250-vms/<VM>.utm/Data/`. If the script can't find it, set `DISK=<path to .qcow2>`.
- [ ] Memory: not collected on UTM (see "Platform differences"), unless the pilot settled on a tested method.
- [ ] Restore "baseline" for the next trial (`utmctl snapshot restore <VM> --snapshot baseline`). Never delete or overwrite a trial snapshot.
- [ ] Clear the trial disc: UTM → `<VM>` → first CD/DVD → **Clear** (it must show `(empty)`). Keep the ISO in `~/itis5250-vms/trial-iso/` as a record; never attach it to another trial.
- [ ] **CG only, after imaging:** delete the trial's chat from the ChatGPT account if it is still there (C0 trials), so later trials start with the same empty sidebar. Do this from a VM restored to baseline, then restore baseline again. Log it in `logs/deviations.md` the first time.

### 4. Analyze a working copy
- [ ] `evidence/<ID>/disk.raw` is the working copy: the original is the snapshot, which analysis never touches. Mount or open it read-only.
- [ ] Autopsy has no macOS build that handles this well. Open `disk.raw` in Autopsy on a Windows machine that is **not** a test VM (or in a separate analysis VM that has never run a trial), and export into `evidence/<ID>/export/` the same sources as in `docs/run_sheet.md` step 4 (Open WebUI DB/uploads/vector_db, Ollama, Chrome profile, pagefile/hiberfil/swapfile, deleted files and unallocated space).
- [ ] **On the Mac (no Windows needed): export with The Sleuth Kit** (`brew install sleuthkit`; Autopsy's engine). Small uploads are MFT-resident, so a raw scan alone does not find them as whole files (seen in OL-C0-R1).
  ```bash
  I=evidence/<ID>/disk.raw; E=evidence/<ID>/export; mkdir -p $E/uploads $E/vector_db
  mmls $I                                   # the large "Basic data partition" start = O (444416 on these VMs)
  fls -o 444416 -r $I | grep -E 'OpenWebUI|User Data/Default/(History|Cache|Local Storage|IndexedDB|Session Storage)'
  icat -o 444416 $I <inode> > $E/<name>     # one per file; check uploads with shasum -a 256
  ```
  OL: `C:\OpenWebUI\data\uploads\*`, `webui.db`, `webui.db-wal`, `webui.db-shm`, `vector_db\` (chroma.sqlite3 + collections), `C:\tmp\`. CG: Chrome `Default\` History, Cache_Data, Local Storage, IndexedDB, Session Storage, Service Worker. Both: pagefile.sys, swapfile.sys.
- [ ] Decode the Chrome cache and LevelDB into `export/decoded/` (ChromeCacheView or `ccl_chromium_reader`), as in the VirtualBox sheet.
- [ ] Score the trial on the Mac:
  ```bash
  .venv/bin/python -m pip install pyahocorasick   # once; the project venv already has it
  .venv/bin/python scripts/score_evidence.py --trial <ID> --evidence evidence/<ID>
  ```
  Run it with the same Python that has `pyahocorasick` (the project `.venv`). Without it the scorer falls back to one pass over the image per pattern: same results, but CG-C2-R3 took over 40 minutes that way instead of about 10. The scorer prints a warning when this happens.
- [ ] The cross-checker re-runs the command and opens at least two of the hits in `analysis/hits/<ID>.csv` in a hex view (Autopsy, or `xxd -s <offset> -l 256 evidence/<ID>/disk.raw` for hits in the image). If the cross-check happens later, rebuild the image first with `scripts/process_trial.sh regen <ID>`, which also re-verifies the hash.
- [ ] Commit `analysis/item_scores.csv`, `analysis/hits/<ID>.csv`, `logs/reply_log.csv` and `logs/hashes.csv`. **Never commit `evidence/` or `evidence-mem/`.**
- [ ] Free the space: `scripts/process_trial.sh release <ID>`. It re-hashes `disk.raw`, and deletes it only if the hash matches and the trial has been scored. The snapshot and `export/` stay.

## When all trials are scored
`python3 scripts/summarize_results.py` writes `analysis/results_tables.md`, `analysis/cell_summary.csv` and `analysis/recovery_chart.png` for the paper.
