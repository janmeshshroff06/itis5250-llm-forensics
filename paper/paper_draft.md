# Comparative Forensic Analysis of Data Persistence and Deletion in Cloud-Based and Local LLMs on Windows 11

Janmesh Shroff, Harsh Bhatewara, Hamsita Tallapragada
ITIS 5250: Computer Forensics, Fall 2026

> **Draft status.** Preparation and Analysis are complete for all 18 trials. Related work and Works Cited still contain `«TODO»`. Do not submit with any `«TODO»` or `«VERIFY»` left.

---

## Overview

Large language model (LLM) chat assistants have become everyday tools, and users routinely paste personal, business and source-code content into them and attach files for analysis. When a user deletes a conversation, they reasonably expect it to be gone. For a forensic examiner, the opposite question matters: after deletion, what does the endpoint still hold, and where?

Two deployment models answer that question very differently. A cloud assistant such as **ChatGPT** stores conversations on the provider's servers and reaches the user through a browser, so anything left on the endpoint is a by-product of the browser: HTTP cache entries, Local Storage, IndexedDB, session files, history, and operating-system paging. A **local** assistant such as **Ollama** serving Llama 3.2 3B behind **Open WebUI** keeps everything on the endpoint by design. Conversations live in a SQLite database (`webui.db`), uploaded files are stored in an uploads folder, and their text is also split into chunks in a local vector store. Deleting a record from SQLite does not necessarily overwrite it: freed pages, the write-ahead log (WAL) and unallocated disk space can all retain the old bytes (SQLite, "Pragma Statements"; SQLite, "Write-Ahead Logging").

This project measures that difference under controlled conditions.

**Research question.** After application-level deletion and browser-data clearing, how much conversation and uploaded-file content is recoverable from Windows 11 disk evidence, and does recovery differ between ChatGPT in Chrome and Ollama with Open WebUI?

- **H1:** The local environment (Ollama + Open WebUI) yields a higher recovery rate than the cloud environment.
- **H0:** Recovery rates do not differ between the environments.

**Scope.** We examine the Windows endpoint only. We do not examine OpenAI's servers, network traffic or account-side data exports. Memory was not captured (see Threats to validity); all results are from disk evidence.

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

Each environment ran in its own Windows 11 ARM64 virtual machine (Windows 11 2026 Update, version 26H2, build 26300, installed from Microsoft's official ARM64 ISO). The VMs ran under UTM 5.0.9 with the QEMU backend on an Apple M5 Mac with 16 GB of RAM, one VM at a time. Each VM had 8 GB of RAM, 6 virtual CPU cores and a 60 GB NVMe virtual disk stored as a qcow2 file. BitLocker and device encryption were off so the disk image could be searched. Windows Search indexing, OneDrive and Offline Files were disabled so they would not make additional, uncontrolled copies of content. Chrome 158.0.8127.89 (ARM64) was installed and never signed in, so sync was never on.

The CG VM was logged into a dedicated ChatGPT test account on the Free plan, with memory off and the remaining settings at their defaults (including "Improve the model for everyone", which is on by default). The OL VM ran Ollama 0.40.19 (native ARM64 build) serving `llama3.2:3b` on the CPU, and Open WebUI 0.13.5, installed with `pip` on Python 3.11.9 (x64, running under Windows' x64 emulation). Open WebUI ran in single-user mode (no sign-in), and its data directory was fixed at `C:\OpenWebUI\data` so artifact paths were identical across trials. The OL VM was cloned from the CG VM before the ChatGPT sign-in, and its Chrome profile was then deleted so no chatgpt.com data carried over. After setup, each VM was saved as a UTM **baseline snapshot**, and every trial started from it.

### Ground truth

A script (`scripts/make_trial_materials.py`, fixed random seed) generated unique materials for every trial:

- **Six prompts**, each ending with a unique marker such as `PRM-C099A9DF84`, which the model is asked to repeat at the end of its reply.
- **Two upload files**: a text memo containing a `FILA-…` marker and a CSV table containing a `FILB-…` marker. Their SHA-256 hashes are recorded in `trial_materials/ground_truth.csv`.

Each model reply was copied verbatim, using the interface's copy button, into a reply log kept on the host (`logs/reply_log.csv`). That gives **14 scored items per trial**: 6 prompts, 6 replies and 2 files. Because every marker is unique to one trial and one item, a hit cannot come from another trial. To prevent false positives, the project repository and ground truth were never placed on a VM disk. Prompts were pasted from the host. Upload files were attached directly from a per-trial, read-only disc image (ISO) attached to the VM's CD drive; it held only that trial's two files, hash-checked against the ground truth, and it is a separate file on the host, so it is never part of the VM's disk image. Any copy found on the VM disk was therefore created by Chrome or the application.

### Procedure

The full checklist is in `docs/run_sheet_utm.md`. In summary, for each trial:

1. Restore the baseline snapshot and open a new chat.
2. Enter the six prompts, logging each reply verbatim with a timestamp. Upload both files.
3. Apply the assigned condition (C0–C2), recording exactly what the user interface offered.
4. Wait a fixed **10 minutes** after the final action, so background writes (cache flushes, WAL checkpoints) settle the same way every time.
5. **Pause** the VM and power it off from the host (no guest shutdown, which would trigger extra writes). Save the stopped disk as a UTM snapshot named after the trial (the preserved original), convert that snapshot to a raw image with `qemu-img convert -O raw`, and record the image's SHA-256 in `logs/hashes.csv`.
6. Restore the baseline and detach the trial disc. Analyze only the hash-verified raw image.

### Tools

| Purpose | Tool |
|---|---|
| Preservation, imaging and hashing | UTM snapshots, `qemu-img` 11.1.3 (`convert -O raw`), `shasum -a 256` (SHA-256) |
| File-system analysis, allocated and deleted files, unallocated space | The Sleuth Kit 4.15.0 (`mmls`, `fls`, `icat`, `blkstat`, `ifind`, `ffind`) through `scripts/export_artifacts.sh` and `scripts/locate_hits.sh` |
| SQLite inspection | `sqlite3` 3.54.0 (read-only) |
| LevelDB (Chrome IndexedDB) log decoding | `scripts/leveldb_log_state.py` (this project) |
| Recovery scoring and summaries | `scripts/score_evidence.py`, `scripts/summarize_results.py`, `scripts/summarize_locations.py` (this project) |

### Scoring

`score_evidence.py` searches the whole raw image (including unallocated space, `pagefile.sys` and `hiberfil.sys`) and the exported, decoded artifacts. It searches for each item as UTF-8, UTF-16LE and JSON-escaped text, because SQLite, Chrome storage and HTTP cache encode text differently. Each item is scored as:

- **Complete:** for a prompt, its full text was found. For a reply, its full verbatim text from the reply log was found. For a file, its exact bytes were found, so they match the ground-truth SHA-256.
- **Partial:** only the item's marker, or a 40-byte segment of its text, was found.
- **Absent:** nothing was found.

Some applications keep a plain-text copy of a message rather than the text the user saw. ChatGPT, for example, stores each reply in its IndexedDB search index with Markdown removed and line breaks collapsed to spaces, so a byte-exact search for the copied reply misses text that is fully present. We therefore report a second, **normalized** score alongside the strict one: a prompt or reply also counts as complete if its normalized text (Markdown headings, bold, code marks, list bullets, numbers and checkboxes removed; all whitespace collapsed to single spaces) is found. Files are never normalized; a file is complete only if its exact bytes are found. The strict score is unchanged, and every trial was scored both ways with the same script.

A prompt and its reply share a marker. A marker found inside a complete prompt therefore counts for the prompt only, not the reply. The **primary measure** is the percentage of the 14 items recovered *complete*. Partial recovery and evidence locations are reported alongside it. A second team member independently re-ran each trial's scoring and confirmed at least two hits per trial in a hex viewer «VERIFY: cross-check not yet done; update with who did it and the tool used». With three repetitions per cell, we report every trial and the range, and draw descriptive rather than inferential conclusions.

---

## Analysis

All numbers in this section come from `analysis/results_tables.md`, `analysis/cell_summary.csv`, `analysis/location_table.md`, `analysis/hits/*.csv` and `analysis/crosscheck/findings.md`. Results cover all 18 trials. CG-C2-R2 is scored out of 13 items: ChatGPT's Free-plan attachment limit was reached before the second file could be uploaded, so that file is not applicable.

### Overall recovery

| Environment | Condition | Trials | Mean % complete (strict) | Range (strict) | Mean % complete (normalized) | Mean % complete or partial |
|---|---|---|---|---|---|---|
| ChatGPT (Chrome) | C0 | 3 | 42.9 | 42.9–42.9 | 81.0 | 100.0 |
| ChatGPT (Chrome) | C1 | 3 | 42.9 | 42.9–42.9 | 85.7 | 100.0 |
| ChatGPT (Chrome) | C2 | 3 | 44.0 | 42.9–46.2 | 85.5 | 97.6 |
| Ollama + Open WebUI | C0 | 3 | 100.0 | 100.0–100.0 | 100.0 | 100.0 |
| Ollama + Open WebUI | C1 | 3 | 88.1 | 85.7–92.9 | 88.1 | 100.0 |
| Ollama + Open WebUI | C2 | 3 | 85.7 | 85.7–85.7 | 85.7 | 100.0 |

![Figure 1](../analysis/recovery_chart.png)

**Figure 1.** Percentage of each trial's items recovered complete, by condition. Left: strict score (exact text). Right: normalized score (formatting removed). Dots are individual trials; bars show the range across the three repetitions.

Of the 251 items scored across the 18 trials, 250 were found at least partially. The one exception was the uploaded table in CG-C2-R3, whose marker was not found anywhere on that disk (see Notable observations). Apart from that item, no condition removed all trace of any prompt, reply or file from the disk.

**Positive control (C0).** Open WebUI recovered all 14 items complete in all three trials. ChatGPT reached 6 of 14 under the strict score in every trial and 12, 11 and 11 of 14 under the normalized score. The difference between the two scores is entirely in the replies. ChatGPT keeps its copy of each reply as plain text, with Markdown removed and line breaks collapsed, so a byte-exact search for the copied reply fails even though the text is present. Under either score, the two uploaded files were only ever partial on the ChatGPT side. So 12 of 14 is the most the endpoint offered for ChatGPT even with nothing deleted.

**After application deletion (C1).** Open WebUI recovered 12, 12 and 13 of 14 complete. All prompts and replies remained complete. The uploaded files dropped to partial: their stored originals were deleted, but their markers and text remained in the database's write-ahead log and the vector store. ChatGPT's scores did not change from C0: 6 of 14 strict and 12 of 14 normalized in all three trials.

**After clearing Chrome data (C2).** Open WebUI recovered 12 of 14 complete in all three trials, the same as C1, because its data lives outside Chrome. ChatGPT's scores were nearly unchanged: 6 of 14, 6 of 13 and 6 of 14 strict, and 12 of 14, 12 of 13 and 11 of 14 normalized. But the score hides a change in where the evidence was: after the clear, almost all of it was in unallocated space, as the next section shows.

Under the strict score, Open WebUI retained more than ChatGPT in every condition (85.7–100% against 42.9–46.2%). Under the normalized score, the environments were close after deletion: 88.1% against 85.7% at C1, and 85.7% against 85.5% at C2.

### Where the evidence was found

For each item, the table counts the locations holding the evidence that set its score. For a complete item, that means the locations where its full text (or a file's exact bytes) was found. For a partial item, it means the locations where its marker or a text segment was found. An item found in several locations counts once in each. "Unallocated space only" means the item was found in the raw image but in no exported file. For CG-C2, `scripts/locate_hits.sh` confirmed that every such hit lies in unallocated clusters.

**Ollama + Open WebUI** (42 items per condition):

| Location | C0 | C1 | C2 |
|---|---|---|---|
| `webui.db-wal` (SQLite write-ahead log) | 24 | 41 | 42 |
| `webui.db` (main database file) | 12 (OL-C0-R1 only) | 0 | 0 |
| `uploads\` (stored upload originals) | 6 | 0 | 0 |
| `vector_db\chroma.sqlite3` (vector store chunks) | 0 | 6 | 6 |
| `vector_db\<id>\data_level0.bin` (vector index files) | 0 | 12 | 14 |
| `pagefile.sys` | 0 | 1 | 0 |

**ChatGPT in Chrome** (42, 42 and 41 items):

| Location | C0 | C1 | C2 |
|---|---|---|---|
| IndexedDB `https_chatgpt.com_0.indexeddb.leveldb\000004.log` | 42 | 42 | 0 |
| `Sessions\Session_<n>` | 3 | 3 | 3 |
| `History` | 3 | 3 | 0 |
| Unallocated space only | 0 | 0 | 37 |

**Open WebUI.**
- In C0, prompts and replies were in the database's write-ahead log, not yet checkpointed into the main `webui.db` file. The exception was OL-C0-R1, where they were in `webui.db`.
- Deleting the chat did not remove the rows' earlier page images from the WAL. After C1 and C2, the WAL held every prompt and reply in every trial.
- The upload originals in `uploads\` were gone after deletion. Each file's extracted text remained in the vector store (`chroma.sqlite3`) and as file records in the WAL.
- In two trials the vector-index files also held the whole conversation (see Notable observations).
- Clearing Chrome removed nothing from any of these locations, because Open WebUI stores its data in its own folder, not in the browser.

**ChatGPT.**
- Everything the endpoint held was in Chrome's IndexedDB for chatgpt.com, in the LevelDB write-ahead log `000004.log`. The first prompt was also in `History` and `Sessions`, as the page title, which ChatGPT sets from the first prompt.
- No hits were found in Chrome's HTTP cache, Code Cache or Local Storage in any trial.
- **C1:** decoding the log showed what the in-app delete changed. In C0, one live record (`codex.browser.persistedAtomState`) held the whole conversation. After deletion, that record was rewritten without the conversation. No live record held prompts 2–6, the replies or the file markers. The hundreds of hits are older versions of records that LevelDB keeps in its log until compaction. The exception was prompt 1, which stayed in a live record, the composer's prompt history, in all three C1 trials.
- **C2:** clearing Chrome data removed the chatgpt.com IndexedDB folder; no entry for it, live or deleted, remained in the file system. Of the 41 items scored, 37 were found only in unallocated clusters: 228 of 229 clusters with hits in CG-C2-R1, 159 of 160 in CG-C2-R2 and 200 of 202 in CG-C2-R3. Three of the remaining four were prompt 1, still in a live `Sessions` file in each trial, which the clear did not remove. The fourth was CG-C2-R3's table, which was not found at all. In CG-C2-R3, prompt 1 was also in a live Windows system file (see Notable observations).

### Item types

- **Prompts:** complete in every trial of both environments.
- **Replies:**
  - Open WebUI: complete in every trial.
  - ChatGPT: partial under the strict score in every trial. Under the normalized score, all six replies were complete in each trial except CG-C0-R2, CG-C0-R3 and CG-C2-R3, where reply 3 stayed partial (see Notable observations).
- **Uploaded files** were the clearest difference between the environments.
  - Open WebUI kept exact copies in `uploads\` until the files were deleted. After deletion, the files were partial in 11 of 12 cases, with their text recoverable from the vector store and the WAL. The exception was OL-C1-R3's memo, which was still complete: its whole text sat in a single vector-store chunk.
  - ChatGPT: no text from either uploaded file was found on the disk in any trial, not even a 40-byte segment. The file markers that made the files "partial" all came from ChatGPT's own summary replies, which quote the marker. The file content itself appears to have stayed on OpenAI's servers.

### Notable observations

- **Deleting in Open WebUI is two steps.** Deleting a chat in Open WebUI 0.13.5 did not delete its uploaded files. They remained listed under Settings → Data Controls → Manage Files and had to be deleted there separately. Even then, the files' vector-store collections remained in `chroma.sqlite3`.
- **Deleting in ChatGPT is one step.** ChatGPT's delete dialog offered "Also delete files uploaded or created in this chat", ticked by default. The Library and Data controls had no separate list of uploaded files, so nothing further could be deleted from the interface.
- **Vector-index files hold copies of the conversation.** In OL-C1-R3 and OL-C2-R2, one of the vector-index files (`data_level0.bin`, in a collection created for an uploaded file) contained a complete Ollama `/api/chat` request: the whole conversation as JSON. This happened in 2 of the 16 index files examined. The index appeared unused (its link-list file was empty), and the bytes are inside the file's valid data, not slack space. The most likely cause is that the index library writes its memory buffer to disk without clearing it first, so earlier contents of the Open WebUI process's memory end up in the file. That explanation is an inference, not proven. The copy sits in a live file that deleting the chat does not remove. It explains OL-C1-R3's 13 of 14.
- **The local model often did not repeat the marker.** Llama 3.2 3B left the marker out of 29 of its 54 replies: 9 of 18 at C0, 8 of 18 at C1 and 12 of 18 at C2. Many of these replies were short refusals such as "I can't fulfill this request." Such replies were still scored by matching their full logged text, but a short generic refusal is weak evidence, because the phrase is not unique to the trial. ChatGPT included the marker in all 54 of its logged replies.
- **Interactive replies.** In CG-C0-R2, CG-C0-R3 and CG-C2-R3, ChatGPT answered prompt 3 with an interactive diagram. The copy button's text included the diagram's control labels, which the stored copy did not have, so reply 3 stayed partial under both scores. Checking by hand confirmed that the full answer text was present: in IndexedDB for the C0 trials, and in the raw image for CG-C2-R3.
- **Attachment limit.** In CG-C2-R2, ChatGPT's Free plan refused the second upload ("You're out of attachments for now"). The trial was completed without it, and that file is excluded from the trial's denominator. CG-C2-R3 was run after the limit reset, and both of its uploads were accepted.
- **Unallocated space is not guaranteed.** In CG-C2-R3, the table was uploaded and summarized normally, but after the Chrome clear its marker was not found anywhere in the disk image, so the item scored absent. In the other two C2 trials, the same kind of record survived in unallocated clusters. Carving freed space recovers what has not yet been reused, and which records survive varies from trial to trial.
- **A Windows system file held prompt 1.** In CG-C2-R3, prompt 1 was also found in a live file of the Windows Data Sharing service, `C:\Windows\System32\config\systemprofile\AppData\Local\DataSharing\Storage\DSStmp.log`. Prompts were pasted into the VM through the shared clipboard, so this copy may come from the clipboard rather than from Chrome; that is an inference. It does not change any score, because prompt 1 was also in Chrome's `Sessions` file.
- **Repetitions agreed closely.** Within each cell, trials differed by at most one item. The only differences were OL-C1-R3 (the vector-index copy), the interactive replies in CG-C0-R2, CG-C0-R3 and CG-C2-R3, CG-C2-R2's missing upload and CG-C2-R3's unrecovered table.

### Supplemental: memory

Memory was not captured. UTM offers no equivalent of the memory-dump command planned for VirtualBox, and no tested alternative was set up, so all results are from disk.

### Threats to validity

- Three repetitions per cell support descriptive comparison only, not statistical significance.
- Results apply to the software versions tested. Chrome, ChatGPT's web client and Open WebUI change storage behavior between releases.
- The 10-minute delay and the pause-before-imaging method are fixed choices. Longer real-world use would overwrite more freed space.
- A virtual disk differs from a physical SSD, where TRIM can erase freed blocks.
- The planned reboot condition (C3) was not run, so the study cannot say whether a restart removes or preserves the remaining artifacts (for example SQLite WAL checkpointing or pagefile contents at shutdown).
- **Platform.** The study ran on UTM (QEMU) with Windows 11 ARM64 on Apple silicon rather than the planned VirtualBox with x64 Windows. The applications' storage formats are not expected to differ, but Open WebUI's Python ran under x64 emulation.
- **Normalized score.** The normalized score was added after the first ChatGPT trial showed that strict matching missed text that was fully present. Every trial was re-scored with the same script, and both scores are reported.
- **Upload method.** Upload files came from a read-only trial disc instead of a read-only shared folder (a shared folder in UTM caches files on the guest disk).
- **Open WebUI setup.** It ran in single-user mode without sign-in, to avoid a sign-in in every trial.
- **ChatGPT account state.** After each CG C0 trial, the trial chat was deleted from the account in a separate session, so that the next trial started with an empty chat list.
- **Account and plan.** ChatGPT used a Free-plan account. Its attachment limit removed one file from CG-C2-R2, and server-side behavior outside the endpoint was not observed.
- **Weak replies.** Many local-model replies were short refusals. Their matches are weak evidence of a specific conversation, even though each trial started from a clean baseline.
- **Prompt 1.** Prompt 1 was found in several places that hold the page title (History, Sessions, prompt history). Its survival reflects ChatGPT naming the chat after the first prompt, not a general retention of prompts.

---

## Conclusion

Under the strict score, the local environment retained more in every condition. Ollama with Open WebUI recovered 100%, 88.1% and 85.7% of items complete at C0, C1 and C2, against 42.9%, 42.9% and 44.0% for ChatGPT in Chrome. H0 is therefore rejected descriptively, and the results support H1. With only three repetitions per cell, this is a descriptive result, not a statistical test.

The normalized score shows where the difference lies. Once Markdown and whitespace are ignored, prompts and replies were recovered at almost the same rate after deletion: 88.1% against 85.7% at C1, and 85.7% against 85.5% at C2. The environments differed less in how much conversation text survived than in what was kept and where:
- **Uploaded files:** Open WebUI stored exact copies of uploaded files, and after deletion their text remained in its vector store and write-ahead log. No text of an uploaded file was ever found on the ChatGPT endpoint, only the markers quoted in ChatGPT's own summaries.
- **Where the evidence stayed:** Open WebUI's evidence stayed in live, allocated files (`webui.db-wal` and `vector_db\`) through both deletion steps. ChatGPT's evidence survived the in-app delete only as superseded records in the IndexedDB LevelDB log. After the Chrome clear, it survived almost only in unallocated space (37 of 41 items), where recovery is not guaranteed: one uploaded file's trace was lost entirely.

**For investigators.**
- **Open WebUI:** look first in `webui.db-wal`, `vector_db\chroma.sqlite3` and the vector-index files under `vector_db\`, and in `uploads\` if the files were not deleted. Deleting chats or clearing the browser does not remove these.
- **ChatGPT in Chrome:**
  - Look first in the chatgpt.com IndexedDB folder. Decode its `.log` file record by record, because deleted conversations remain as superseded versions until compaction.
  - Check `Sessions` and `History`, which keep the chat title, and with it the first prompt.
  - Search ChatGPT text in normalized form, without Markdown, or matches will be missed.
  - If the browser data has been cleared, acquire the disk quickly and carve unallocated space, since what remains there is overwritten as the system keeps running.

**For users.** Deleting a chat in either application did not remove it from the computer within 10 minutes:
- **Open WebUI:** the conversation stays in its database files, and uploaded files need a separate deletion. Even then, their text stays in the vector store.
- **ChatGPT:** the in-app delete left the conversation in Chrome's storage. Clearing browsing data removed the files but left most of the content recoverable from free disk space. The first prompt survived every step in Chrome's session file, most likely as the tab's title.

**Future work.** Further studies could test:
- the reboot condition (C3) that was dropped here, and longer delays between deletion and imaging
- physical SSDs with TRIM, and memory capture
- other local front-ends and the ChatGPT desktop app, including whether those clients store uploaded files on the endpoint

---

## Works Cited

Kent, Karen, et al. *Guide to Integrating Forensic Techniques into Incident Response*. NIST Special Publication 800-86, National Institute of Standards and Technology, 2006.

Ollama. *Ollama*. GitHub, github.com/ollama/ollama. Accessed 1 Dec. 2026.

Open WebUI. *Open WebUI Documentation*. docs.openwebui.com. Accessed 1 Dec. 2026.

SQLite. "Pragma Statements Supported by SQLite." *SQLite*, sqlite.org/pragma.html. Accessed 1 Dec. 2026.

SQLite. "Write-Ahead Logging." *SQLite*, sqlite.org/wal.html. Accessed 1 Dec. 2026.

«TODO: add every reference from the proposal in MLA 9 format, in alphabetical order, including the Murtuza source with corrected details.»
