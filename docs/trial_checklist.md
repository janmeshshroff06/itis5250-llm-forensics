# Trial Run Checklist

Follow this for every trial so all 24 are done the same way. Anything marked **(pilot)** must be confirmed in the pilot run and then written into `docs/protocol.md` before formal trials start. Log every departure from these steps in `logs/deviations.md` with the trial ID.

---

## 0. Before anything: hardware reality check

The proposal assumed 16 GB RAM and 100 GB disk **per VM**. The laptop checked on 2026-11-29 has **15.6 GB RAM total, 4 cores, and only 11 GB free on C:**, with VirtualBox installed. That cannot hold one Windows 11 VM, let alone evidence images. Before building anything:

| Need | Minimum that works | Why |
|---|---|---|
| External SSD/HDD (NTFS) | 1 TB, USB 3 | VMs + one disk image per trial (~20-35 GB each, ~24 of them) |
| VM RAM | 6 GB (ChatGPT VM), 8 GB (Ollama VM) | Host keeps ~7 GB; run **one VM at a time** |
| VM vCPU | 4 | Llama 3.2 3B runs on CPU only |
| VM disk | 60 GB **dynamically allocated** | Only used space is written to the external drive |

If no external drive is available, use the university forensic lab (proposal backup option) and record that in the Preparation section. Use the same VM settings in both environments; record the actual numbers in `logs/system_info_*.txt`.

Store everything (VMs, images, staging folder) on the external drive, e.g. `E:\LLMLab\`.

---

## 1. One-time setup

### 1a. Both VMs (VirtualBox)
1. Create the VM: Windows 11 64-bit, settings from the table above, TPM 2.0 + Secure Boot on, disk 60 GB dynamic VDI, on the external drive.
2. Install Windows 11 with a **local** account named `labuser` (same name in both VMs). Install all pending updates once, then pause Windows Update for the study period.
3. Install VirtualBox Guest Additions. Enable **Devices > Shared Clipboard > Bidirectional**.
4. Create a VirtualBox **shared folder** pointing at the host staging folder `E:\LLMLab\staging` (read-only, auto-mount). Upload files are read from here, so the originals are **never written to the guest disk**.
5. Turn off Windows clipboard history (Settings > System > Clipboard) so clipboard data is not deliberately kept.
6. Install Google Chrome; record the version (`chrome://version`). Turn off Chrome auto-update for the study if possible; otherwise record the version at every trial.
7. Run `scripts/collect_system_info.ps1` inside the VM and save the output to the host `logs/` folder.

### 1b. ChatGPT VM (CG) extra steps
1. Sign in to the **dedicated study ChatGPT account** in Chrome (a team member types the password; never store it in the repo). Same account and settings every trial.
2. In ChatGPT settings, record: model used, Memory on/off, "Improve the model" on/off, chat history on/off. Keep these identical for all trials **(pilot)**.

### 1c. Ollama VM (OL) extra steps
1. Install Ollama for Windows; run `ollama pull llama3.2:3b`; record `ollama --version` and the model digest from `ollama list`.
2. Install Open WebUI. Recommended for this laptop: **native install without Docker** (Docker Desktop needs nested virtualization, which is unreliable in VirtualBox on a laptop):
   ```powershell
   winget install Python.Python.3.11
   py -3.11 -m pip install open-webui
   setx DATA_DIR "C:\LLMLab\OpenWebUIData"
   ```
   Open a new terminal and start it with `open-webui serve`, then browse to `http://localhost:8080` in Chrome **(pilot: confirm DATA_DIR is honoured and `webui.db` appears in `C:\LLMLab\OpenWebUIData`)**. Record `pip show open-webui` version.
3. Create the Open WebUI admin account (local only), select `llama3.2:3b` as default model, and record the default settings. If the team uses Docker instead, record that choice and image all extra virtual disks (WSL `ext4.vhdx`) too.

### 1d. Baseline snapshot
With each VM fully set up, signed in, and Chrome closed: shut down Windows normally, then take a VirtualBox snapshot named **`Baseline`**. Every trial restores this snapshot. Record the snapshot date in `logs/`.

### 1e. Pilot (one CG and one OL run, not counted)
Run sections 2-5 once per environment with the `PILOT` label. Confirm: uploads work, deletion controls exist (write down their exact names and menu paths), acquisition and hashing work, and `scripts/score_recovery.py` finds the markers in the C0 pilot image. Agree the fixed delay and Chrome clearing options and mark them **Agreed** in `docs/protocol.md`.

---

## 2. Trial order (balanced, and safe if time runs out)

Run in rounds so every condition gets at least one repetition before any gets a third:

| Round | Order |
|---|---|
| R1 | CG-C0, OL-C0, CG-C1, OL-C1, CG-C2, OL-C2, CG-C3, OL-C3 |
| R2 | OL-C3, CG-C3, OL-C2, CG-C2, OL-C1, CG-C1, OL-C0, CG-C0 |
| R3 | CG-C2, OL-C2, CG-C0, OL-C0, CG-C3, OL-C3, CG-C1, OL-C1 |

If the deadline forces fewer trials, stop at the end of a round and report the number of repetitions completed as a limitation. Do not drop single cells.

---

## 3. Per-trial procedure

Fill one row in `logs/trial_log.csv` as you go (copy `logs/trial_log_template.csv` the first time). Times are local, to the second.

**Before starting**
1. Copy only this trial's two upload files (`memo_<ID>.txt`, `table_<ID>.csv`) from `trial_materials/<ID>/` to the host staging folder `E:\LLMLab\staging`. Empty the staging folder of every other trial's files.
2. Check the two hashes match `ground_truth.csv`:
   ```powershell
   Get-FileHash -Algorithm SHA256 E:\LLMLab\staging\*
   ```
3. Restore the snapshot: `VBoxManage snapshot "<VM name>" restore Baseline`, then start the VM. Record `start_time`.

**Generate data**
4. Open Chrome, open a **new** conversation (ChatGPT: chatgpt.com; Ollama: `http://localhost:8080`).
5. For prompts 1-6 from `trial_materials/<ID>/prompts.txt` (open the file **on the host**, never inside the VM): copy the prompt on the host, paste it into the chat, send, wait for the full reply.
6. After each reply, click the app's **copy** button on the reply and paste it into `logs/reply_log.csv` on the host (copy `trial_materials/reply_log_template.csv` there once; column `verbatim_text`), with `timestamp_local`, and `yes/no` in `reply_contains_marker`. Use the copy button, not a mouse selection, so formatting is kept as the app stores it.
7. Upload both files from the shared folder (`\\VBoxSvr\staging` or the auto-mounted drive letter) into the same conversation, and send a short message: `Summarize the attached files.` Record the upload time. (This extra message is not scored.)
8. Take screenshots of the conversation and the uploads; save them on the host as `logs/screenshots/<ID>_01.png`, etc.

**Apply the condition** (record exact clicks and times in `actions`)
- **C0**: do nothing. Leave Chrome open.
- **C1**: delete the conversation with the app's delete control; delete both uploaded files with any separate file/library control the app offers **(pilot: record menu path)**. Leave Chrome open.
- **C2**: do C1, then in Chrome open `chrome://settings/clearBrowserData` > *Advanced* > Time range **All time**, tick exactly: Browsing history, Download history, Cookies and other site data, Cached images and files **(pilot: confirm and freeze this list)**. Click *Delete data*. Close Chrome.
- **C3**: do C2, then restart Windows (Start > Power > Restart). After it reaches the desktop, sign in to the Windows account if prompted but **do not open Chrome**.

**Wait and acquire**
9. Wait the agreed fixed delay (proposal: 5 minutes) after the final action. Record `final_action_time`.
10. Pause the VM: `VBoxManage controlvm "<VM name>" pause`. Record `pause_time`.
11. Optional memory capture (supplemental, reported separately):
    ```powershell
    VBoxManage debugvm "<VM name>" dumpvmcore --filename E:\LLMLab\evidence\<ID>\<ID>_mem.elf
    ```
12. Power the VM off **without** a guest shutdown (state stays exactly as paused): `VBoxManage controlvm "<VM name>" poweroff`.
13. Export the current disk state as a single standalone image (find the current disk UUID with `VBoxManage showvminfo "<VM name>" --machinereadable | findstr vdi`):
    ```powershell
    VBoxManage clonemedium disk <current-disk-UUID> E:\LLMLab\evidence\<ID>\<ID>.vmdk --format VMDK
    ```
    **(pilot: confirm the clone contains the full merged disk by opening it in FTK Imager / Autopsy.)**
14. Hash and register the evidence (this also writes `logs/evidence_register.csv`):
    ```powershell
    .\scripts\hash_evidence.ps1 -TrialId <ID> -Path E:\LLMLab\evidence\<ID> -Operator "<name>"
    ```
15. Make the working copy, hash it, and confirm the hash matches the original before any analysis:
    ```powershell
    .\scripts\hash_evidence.ps1 -TrialId <ID> -Path E:\LLMLab\working\<ID> -Operator "<name>" -Verify
    ```
16. Restore the `Baseline` snapshot so the VM is ready for the next trial.

---

## 4. Analysis per trial (on working copies only)

1. **Raw search (finds deleted data too):**
   ```powershell
   python scripts\score_recovery.py scan --trial <ID> --evidence E:\LLMLab\working\<ID>\<ID>.vmdk
   ```
2. **Logical exports (gives file paths):** with FTK Imager, export the Chrome profile (`Users\labuser\AppData\Local\Google\Chrome\User Data\`), `C:\LLMLab\OpenWebUIData\` (OL only), `pagefile.sys`, and `$Recycle.Bin` into `E:\LLMLab\exports\<ID>\`, then:
   ```powershell
   python scripts\score_recovery.py scan --trial <ID> --evidence E:\LLMLab\exports\<ID>
   ```
3. Chrome compresses some stores (Cache and IndexedDB). Hits there may be missed by the raw search. Note this in Limitations unless the team decodes them with an extra tool during the pilot.
4. Open `webui.db` and `webui.db-wal` (OL) in DB Browser for SQLite; screenshot any recovered rows with the marker highlighted.
5. In Autopsy, run a keyword search for the trial's markers to get file paths and allocation status (allocated / unallocated / slack); screenshot and caption.
6. A second team member re-runs the scan on their copy and initials `cross_check_by` in the trial log.

---

## 5. After all trials
```powershell
python scripts\score_recovery.py summarize
```
This writes `analysis/summary_by_trial.csv` and `analysis/summary_by_cell.csv` for the results tables and charts.
