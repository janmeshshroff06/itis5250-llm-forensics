# Run sheet (one copy per trial)

Follow this exactly for every trial. Anything you do differently goes in `logs/deviations.md` with the trial ID.
Time per trial is about 45 min (15 hands-on, 10 waiting, 20 imaging and scanning). Split the 18 trials (24 planned; C3 dropped) across the three of us and run them in parallel on separate VMs.

## One-time setup (both VMs)
- [ ] Windows 11 VM, 60 GB virtual disk, **BitLocker / device encryption OFF** (otherwise the image is ciphertext and nothing is searchable).
- [ ] Turn off Windows Search indexing and OneDrive sync (they copy text to extra places and differ between runs).
- [ ] Chrome installed, signed out of Chrome sync, default settings.
- [ ] **CG VM:** log into the dedicated ChatGPT test account in Chrome. Settings → Data controls: memory off, record the "Improve the model" setting. Same for all trials.
- [ ] **OL VM:** install Ollama, run `ollama pull llama3.2:3b`. Install Open WebUI natively (`pip install open-webui`) with a fixed data folder:
  `setx DATA_DIR C:\OpenWebUI\data`, then `open-webui serve` and use it in Chrome at `http://localhost:8080`. Create the admin account.
- [ ] Take the snapshot **"baseline"**. Every trial starts from it.
- [ ] Create a **read-only** VirtualBox shared folder from the host to the VM (e.g. `\\VBOXSVR\trial`). Before each trial, put only that trial's two upload files in it. Nothing from this repo is ever copied onto the VM disk.

## Per trial: `<TRIAL_ID>` = e.g. `OL-C2-R3`
**Operator:** ______ **Cross-checker:** ______ **Date:** ______

### 1. Generate data
- [ ] Restore snapshot "baseline". Record start time: ______
- [ ] Check upload files on the host: `Get-FileHash memo_<ID>.txt, table_<ID>.csv` matches `ground_truth.csv`.
- [ ] Put `memo_<ID>.txt` and `table_<ID>.csv` in the host's read-only shared folder. Open `prompts.txt` **on the host**.
- [ ] Open Chrome and start a new chat (OL: model `llama3.2:3b`).
- [ ] Paste prompts 1-6 from the host (shared clipboard), one at a time, waiting for each reply.
- [ ] After each reply, use the reply's **copy** button and paste it into `logs/reply_log.csv` on the **host**, in the `verbatim_text` cell for that trial and item, with the time. Write `yes`/`no` in `reply_contains_marker`.
- [ ] In the same chat, upload `memo_<ID>.txt` and then `table_<ID>.csv` **directly from the shared folder** (`\\VBOXSVR\trial`), each with the message "Summarize this file." (The replies to uploads are not scored.) Never save them to the VM disk, so any copy found must have been made by Chrome or the application.
- [ ] Disable clipboard sharing until the next trial.

### 2. Apply the condition. Tick only your condition's steps.
- [ ] **C0** Do nothing more. Leave the chat and uploads intact.
- [ ] **C1** Delete the chat from the sidebar (… → Delete → Confirm).
      CG: if Settings → Data controls lists uploaded files, delete them there too.
      OL: also delete both files wherever Open WebUI lists them (Workspace → Knowledge/Files, if present).
      Write down exactly what the UI offered: ______
- [ ] **C2** C1, then in Chrome go to `chrome://settings/clearBrowserData` → Advanced → **All time**, tick Browsing history, Cookies and other site data, and Cached images and files, then Clear data. Close Chrome.
- [ ] **C3 (dropped 2026-11-30, not run)** C2, then restart Windows. Log in, **do not open Chrome**.
- [ ] Record the time of the final action: ______

### 3. Acquire
- [ ] Wait exactly **10 minutes** (the agreed fixed delay; do not change it between trials).
- [ ] **Pause** the VM. Do not shut it down.
- [ ] On the host, copy the VM's disk file(s) to `evidence\<ID>\`. For VirtualBox, convert to raw:
      `VBoxManage clonemedium disk <vm>.vdi evidence\<ID>\disk.raw --format RAW`
- [ ] `Get-FileHash evidence\<ID>\disk.raw -Algorithm SHA256`, then record it in `logs/hashes.csv` (trial_id, file, sha256, time, operator).
- [ ] Optional/supplemental: save the VM's memory with `VBoxManage debugvm <vm> dumpvmcore --filename evidence-mem\<ID>\mem.elf`. Keep it **outside** `evidence\<ID>\` so it is not mixed into the disk score; score it on its own with `--evidence evidence-mem\<ID> --out analysis\memory` and report it separately.
- [ ] Power off the VM and restore "baseline" for the next trial.

### 4. Analyze a working copy
- [ ] Copy `disk.raw` to a working copy and check the hash matches. Never analyze the original.
- [ ] Open the working copy in Autopsy and export these into `evidence\<ID>\export\` (when they exist):

| Source | Path inside the image |
|---|---|
| Open WebUI DB | `C:\OpenWebUI\data\webui.db`, `webui.db-wal`, `webui.db-shm` |
| Open WebUI uploads | `C:\OpenWebUI\data\uploads\` |
| Open WebUI vector store | `C:\OpenWebUI\data\vector_db\` (upload text is chunked here) |
| Ollama | `C:\Users\<user>\.ollama\`, `%LOCALAPPDATA%\Ollama\*.log` |
| Chrome | `%LOCALAPPDATA%\Google\Chrome\User Data\Default\`: `History`, `Cache\Cache_Data\`, `Local Storage\leveldb\`, `Session Storage\`, `IndexedDB\`, `Service Worker\CacheStorage\` |
| Windows | `pagefile.sys`, `hiberfil.sys`, `swapfile.sys` |
| Deleted | Autopsy → Deleted Files and Unallocated Space (export as files) |

- [ ] Chrome cache bodies are often gzip/brotli-compressed and LevelDB blocks are Snappy-compressed, so a raw search can miss them. Also export them decoded (ChromeCacheView, or `ccl_chromium_reader`) into `export\decoded\`.
- [ ] Score the trial. The search covers both the whole raw image (which catches unallocated space) and the exports:
      `python scripts/score_evidence.py --trial <ID> --evidence evidence\<ID>`
      (For speed on raw images, run `pip install pyahocorasick` first.)
- [ ] The cross-checker re-runs the command and opens at least two of the hits listed in `analysis/hits/<ID>.csv` in Autopsy's hex view to confirm them.
- [ ] Commit `analysis/item_scores.csv`, `analysis/hits/<ID>.csv`, `logs/reply_log.csv` and `logs/hashes.csv`. **Never commit `evidence\` or `evidence-mem\`.**

## When all trials are scored
`python scripts/summarize_results.py` writes `analysis/results_tables.md`, `analysis/cell_summary.csv` and `analysis/recovery_chart.png` for the paper.
