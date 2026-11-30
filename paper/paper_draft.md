# Comparative Forensic Analysis of Data Persistence and Deletion in Cloud-Based and Local LLMs on Windows 11

Janmesh Shroff, Harsh Bhatewara, Hamsita Tallapragada
ITIS 5250: Computer Forensics, Fall 2026

> **Draft status.** Overview and Preparation are complete. Analysis and Conclusion contain **no results yet**: every `«TODO»` must be filled from `analysis/` after the trials run. Do not submit with any `«TODO»` left. Citations marked `«VERIFY»` must be checked against the source, and the proposal's references added where marked.

---

## Overview

Large language model (LLM) chat assistants have become everyday tools, and users routinely paste personal, business and source-code content into them and attach files for analysis. When a user deletes a conversation, they reasonably expect it to be gone. For a forensic examiner, the opposite question matters: after deletion, what does the endpoint still hold, and where?

Two deployment models answer that question very differently. A cloud assistant such as **ChatGPT** stores conversations on the provider's servers and reaches the user through a browser, so anything left on the endpoint is a by-product of the browser: HTTP cache entries, Local Storage, IndexedDB, session files, history, and operating-system paging. A **local** assistant such as **Ollama** serving Llama 3.2 3B behind **Open WebUI** keeps everything on the endpoint by design. Conversations live in a SQLite database (`webui.db`), uploaded files are stored in an uploads folder, and their text is also split into chunks in a local vector store. Deleting a record from SQLite does not necessarily overwrite it: freed pages, the write-ahead log (WAL) and unallocated disk space can all retain the old bytes (SQLite, "Database File Format"; «VERIFY»).

This project measures that difference under controlled conditions.

**Research question.** After application-level deletion and browser-data clearing, how much conversation and uploaded-file content is recoverable from Windows 11 disk evidence, and does recovery differ between ChatGPT in Chrome and Ollama with Open WebUI?

- **H1:** The local environment (Ollama + Open WebUI) yields a higher recovery rate than the cloud environment.
- **H0:** Recovery rates do not differ between the environments.

**Scope.** We examine the Windows endpoint only. We do not examine OpenAI's servers, network traffic or account-side data exports. Memory captures are collected as supplemental evidence and reported separately from disk results.

**Related work.** «TODO: insert the proposal's literature review paragraph(s) and citations here: prior work on browser artifact forensics, SQLite deleted-record recovery, and any LLM/chatbot forensics studies cited in the proposal (including the Murtuza reference; confirm its exact title, venue and year).» Digital forensic practice in this study follows the collection, examination, analysis and reporting phases described by NIST (Kent et al.).

---

## Preparation

### Experimental design

We ran **18 trials**: 2 environments × 3 deletion conditions × 3 repetitions. The original plan had a fourth condition (C3, a Windows reboot after C2) for 24 trials; it was dropped for time before any C3 trial was run. Each trial has a unique ID, `<ENV>-<COND>-R<rep>` (for example `OL-C2-R3`).

| Environment | Code | Stack |
|---|---|---|
| Cloud | CG | ChatGPT in Google Chrome, dedicated test account |
| Local | OL | Ollama with `llama3.2:3b`, Open WebUI (native install) accessed in Chrome |

| Condition | Actions after data generation |
|---|---|
| C0 | None. Chats and uploads are left intact (positive control) |
| C1 | Delete the chat and uploaded files using the application's own controls |
| C2 | C1, then clear Chrome browsing history, cookies and site data, and cached images and files for "All time" |

### Test environment

Each environment ran in its own Windows 11 virtual machine (VirtualBox «VERIFY version», 60 GB virtual disk, «TODO RAM/CPU»). BitLocker and device encryption were off so the disk image could be searched. Windows Search indexing and OneDrive were disabled so they would not make additional, uncontrolled copies of content. Chrome «TODO version» was installed with sync signed out. The CG VM was logged into a dedicated ChatGPT test account with memory disabled and identical settings every trial. The OL VM ran Ollama «TODO version» and Open WebUI «TODO version», installed with `pip` and with its data directory fixed at `C:\OpenWebUI\data` so artifact paths were identical across trials. After setup, each VM was saved as a **baseline snapshot**, and every trial started from it.

### Ground truth

A script (`scripts/make_trial_materials.py`, fixed random seed) generated unique materials for every trial:

- **Six prompts**, each ending with a unique marker such as `PRM-C099A9DF84`, which the model is asked to repeat at the end of its reply.
- **Two upload files**: a text memo containing a `FILA-…` marker and a CSV table containing a `FILB-…` marker. Their SHA-256 hashes are recorded in `trial_materials/ground_truth.csv`.

Each model reply was copied verbatim, using the interface's copy button, into a reply log kept on the host (`logs/reply_log.csv`). That gives **14 scored items per trial**: 6 prompts, 6 replies and 2 files. Because every marker is unique to one trial and one item, a hit cannot come from another trial. To prevent false positives, the project repository and ground truth were never placed on a VM disk. Prompts were pasted from the host, and upload files were attached directly from a read-only host shared folder, so any copy found on the VM disk was created by Chrome or the application.

### Procedure

The full checklist is in `docs/run_sheet.md`. In summary, for each trial:

1. Restore the baseline snapshot and open a new chat.
2. Enter the six prompts, logging each reply verbatim with a timestamp. Upload both files.
3. Apply the assigned condition (C0–C2), recording exactly what the user interface offered.
4. Wait a fixed **10 minutes** after the final action, so background writes (cache flushes, WAL checkpoints) settle the same way every time.
5. **Pause** the VM (no guest shutdown, which would trigger extra writes), copy and convert the virtual disk to a raw image, and record its SHA-256 in `logs/hashes.csv`.
6. Analyze a hash-verified working copy only.

### Tools

| Purpose | Tool |
|---|---|
| Imaging and hashing | VBoxManage (`clonemedium --format RAW`), PowerShell `Get-FileHash` (SHA-256), FTK Imager «VERIFY used» |
| File-system analysis, deleted files, unallocated space | Autopsy «TODO version» |
| SQLite inspection | DB Browser for SQLite / `sqlite3` |
| Chrome cache and LevelDB decoding | ChromeCacheView / `ccl_chromium_reader` «VERIFY which» |
| Recovery scoring | `scripts/score_evidence.py` (this project) |

### Scoring

`score_evidence.py` searches the whole raw image (including unallocated space, `pagefile.sys` and `hiberfil.sys`) and the exported, decoded artifacts. It searches for each item as UTF-8, UTF-16LE and JSON-escaped text, because SQLite, Chrome storage and HTTP cache encode text differently. Each item is scored as:

- **Complete:** for a prompt, its full text was found. For a reply, its full verbatim text from the reply log was found. For a file, its exact bytes were found, so they match the ground-truth SHA-256.
- **Partial:** only the item's marker, or a 40-byte segment of its text, was found.
- **Absent:** nothing was found.

Some applications keep a plain-text copy of a message rather than the text the user saw. ChatGPT, for example, stores each reply in its IndexedDB search index with Markdown removed and line breaks collapsed to spaces, so a byte-exact search for the copied reply misses text that is fully present. We therefore report a second, **normalized** score alongside the strict one: a prompt or reply also counts as complete if its normalized text (Markdown headings, bold, code marks, list bullets, numbers and checkboxes removed; all whitespace collapsed to single spaces) is found. Files are never normalized; a file is complete only if its exact bytes are found. The strict score is unchanged, and every trial was scored both ways with the same script.

A prompt and its reply share a marker. A marker found inside a complete prompt therefore counts for the prompt only, not the reply. The **primary measure** is the percentage of the 14 items recovered *complete*. Partial recovery and evidence locations are reported alongside it. A second team member independently re-ran each trial's scoring and confirmed at least two hits per trial in Autopsy's hex viewer. With three repetitions per cell, we report every trial and the range, and draw descriptive rather than inferential conclusions.

---

## Analysis

> «TODO: everything in this section comes from `analysis/results_tables.md`, `analysis/cell_summary.csv`, `analysis/recovery_chart.png` and `analysis/hits/*.csv`. Do not write any number here that isn't in those files.»

### Overall recovery

«TODO: paste the environment × condition table from `results_tables.md` and insert Figure 1 (`recovery_chart.png`).»

**Figure 1.** Percentage of the 14 items per trial recovered complete, by condition. Dots are individual trials; bars show the range across the three repetitions.

«TODO: 2–3 sentences. Did both environments recover everything at C0 (the positive control; if not, explain why)? How did recovery change from C1 to C2 in each environment?»

### Where the evidence was found

«TODO: from `analysis/hits/*.csv`, a table of artifact location × environment, e.g. `webui.db` live rows, `webui.db-wal`, SQLite free pages, `uploads\`, `vector_db\`, Chrome `Cache_Data`, `IndexedDB`, `Local Storage\leveldb`, `pagefile.sys`, unallocated space. Note which locations survived C1 and C2.»

### Item types

«TODO: compare prompts, replies and files (columns in the per-trial table). For example, were uploaded files recovered complete or only partially? Did the chunking in the vector store keep file text after the file was deleted?»

### Notable observations

«TODO: anything unexpected, e.g. what ChatGPT's interface allowed for deleting uploads, replies that omitted the marker (`reply_contains_marker = no`), compressed cache entries that needed decoding, and differences between repetitions.»

### Supplemental: memory

«TODO if collected: results from `analysis/memory/`, reported separately from disk.»

### Threats to validity

- Three repetitions per cell support descriptive comparison only, not statistical significance.
- Results apply to the software versions tested. Chrome, ChatGPT's web client and Open WebUI change storage behavior between releases.
- The 10-minute delay and the pause-before-imaging method are fixed choices. Longer real-world use would overwrite more freed space.
- A virtual disk differs from a physical SSD, where TRIM can erase freed blocks.
- The planned reboot condition (C3) was not run, so the study cannot say whether a restart removes or preserves the remaining artifacts (for example SQLite WAL checkpointing or pagefile contents at shutdown).
- «TODO: deviations from `logs/deviations.md`.»

---

## Conclusion

«TODO: 1 paragraph. Answer the research question directly with the numbers: is H0 rejected descriptively? Which environment retained more, and from which artifacts?»

«TODO: 1 paragraph of implications for investigators (where to look first on each stack) and for users (what deletion does and does not remove on the endpoint).»

«TODO: 1–2 sentences on future work, e.g. physical SSDs with TRIM, other local front-ends, the ChatGPT desktop app, and longer delays.»

---

## Works Cited

Kent, Karen, et al. *Guide to Integrating Forensic Techniques into Incident Response*. NIST Special Publication 800-86, National Institute of Standards and Technology, 2006.

Ollama. *Ollama*. GitHub, github.com/ollama/ollama. Accessed «TODO date».

Open WebUI. *Open WebUI Documentation*. docs.openwebui.com. Accessed «TODO date».

SQLite. "Database File Format." *SQLite*, sqlite.org/fileformat.html. Accessed «TODO date».

SQLite. "Write-Ahead Logging." *SQLite*, sqlite.org/wal.html. Accessed «TODO date».

«TODO: add every reference from the proposal in MLA 9 format, in alphabetical order, including the Murtuza source with corrected details.»
