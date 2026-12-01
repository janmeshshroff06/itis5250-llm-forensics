# Cross-check of open evidence questions (2026-12-01)

These checks used the raw images and exports on the analysis Mac with The Sleuth Kit and two scripts:
- `scripts/locate_hits.sh` maps each raw-disk hit to an NTFS cluster, reports whether that cluster is allocated, and names the file that owns it (`blkstat`, `ifind`, `ffind`).
- `scripts/leveldb_log_state.py` decodes a LevelDB write-ahead log (`.log`).

The tables in this folder (`<TRIAL>.clusters.tsv`) are the raw output of `locate_hits.sh`.

## 1. CG-C2: where is the content after the Chrome clear?

The check covers every raw-disk hit at the `complete` or `normalized` level for prompts and replies, plus the `marker` level for files. Clusters are 4 KiB, and the NTFS partition starts at sector 444416.

| Trial | Clusters with hits | Unallocated | Allocated (owning file) |
|---|---|---|---|
| CG-C2-R1 | 229 | 228 | 1: `Chrome/User Data/Default/Sessions/Session_13440533697169835` (prompt 1 only) |
| CG-C2-R2 | 160 | 159 | 1: `Chrome/User Data/Default/Sessions/Session_13440535963722456` (prompt 1 only) |
| CG-C2-R3 (added after trial 18) | 202 | 200 | 2: `Chrome/User Data/Default/Sessions/Session_13440579967451355` and `Windows/System32/config/systemprofile/AppData/Local/DataSharing/Storage/DSStmp.log` (prompt 1 only, both) |

**Finding:**
- After "Delete browsing data", every recovered reply, prompts 2–6 and the file markers are found only in **unallocated clusters**, not in any live file.
- The only allocated copy is prompt 1, which is in Chrome's live `Sessions` file. That file was not cleared. The hit is UTF-16 text, most likely the saved tab's title, which ChatGPT sets from the first prompt.
- So C2 recovery depends on carving unallocated space. Simply reading the files would find only prompt 1.
- In CG-C2-R3, the uploaded table's marker was not found anywhere in the image (scored absent), so what survives in unallocated space varies by trial.

## 2. CG-C1: are the IndexedDB hits live records or deleted ones?

Every CG-C1 hit inside the profile is in `IndexedDB/https_chatgpt.com_0.indexeddb.leveldb/000004.log`. A raw-byte search of the table file `000005.ldb` found no markers in any C1 trial. Its blocks may be Snappy-compressed, so that search is not conclusive for this one 9 KB file. The log was decoded record by record, and for each key the newest operation decides its current state.

| Trial | Puts / deletes in log | Keys that ever held a prompt-2–6 or file marker | Keys now deleted | Live but rewritten without the marker | Live and still holding the marker |
|---|---|---|---|---|---|
| CG-C0-R1 (control, chat not deleted) | 900 / 448 | 2–10 per item | 1–9 per item | 0 | **1 per item** |
| CG-C1-R1 | 948 / 472 | 4–10 per item | 3–9 per item | 1 per item | **0** |
| CG-C1-R2 | 957 / 476 | 5–10 per item | 4–9 per item | 1 per item | **0** |
| CG-C1-R3 | 948 / 472 | 4–10 per item | 3–9 per item | 1 per item | **0** |

**Finding:**
- In C0, the live record `codex.browser.persistedAtomState` holds the whole conversation (all six prompts, replies and file summaries).
- After the in-app delete (C1), that record is rewritten without the conversation. No live record holds prompts 2–6 or either file marker.
- **Prompt 1 is the exception.** In all three C1 trials it stays in a live record, the composer's `prompt-history` inside the same `persistedAtomState` value, so deleting the chat does not clear it.
- The hundreds of other hits are **older versions of records** that LevelDB keeps in the `.log` until compaction. They are recoverable by carving or decoding the log, but not by opening the database normally.

## 3. OL-C1-R3 and OL-C2-R2: chat text inside `vector_db/<id>/data_level0.bin`

`data_level0.bin` is the level-0 store of a Chroma HNSW vector index (hnswlib). Open WebUI creates one Chroma collection per uploaded file (`file-<uuid>`), so each trial has two HNSW folders.

| Trial | Folder (collection) | Contents |
|---|---|---|
| OL-C1-R3 | `19a16031…` (file-64d3937a…) | A complete Ollama `/api/chat` request starting at byte 0x20: `{"model":"llama3.2:3b","messages":[{"role":"user","content":"Explain in three sentences…` followed by the later prompts and replies. About 36.6 KB of printable text. |
| OL-C1-R3 | `dc57aa85…` | No chat text |
| OL-C2-R2 | `736f3bd5…` | The same kind of `/api/chat` request JSON, about 36.3 KB of printable text |
| OL-C2-R2 | `04fbac11…` | No chat text |
| All other OL trials | both folders | No chat-request JSON |

What the files show:
- Each file is 167,600 bytes, which is 100 slots × 1,676 bytes. One slot fits a 384-dimension MiniLM vector plus its links and label.
- `link_lists.bin` is empty.
- The first 32 bytes look like memory pointers, not an HNSW element.
- NTFS reports the files as allocated, with `init_size` equal to the file size (for example, inode 97128 in OL-C1-R3). So these bytes are part of the file's valid data, not slack space.

**Most likely explanation (an inference, not proven):**
- hnswlib allocates the level-0 buffer without zeroing it and writes the whole buffer to disk.
- Whatever the Open WebUI process last kept in that memory ends up in the file. In two trials, that was the JSON request sent to Ollama, which holds the whole conversation.
- This is a memory-to-disk leak. It happens in only some trials: 2 of the 16 HNSW files checked (8 OL trials × 2), one in each affected trial. OL-C0-R1 was exported in the older layout and was not part of this check.
- It explains why OL-C1-R3 recovered 13/14 items, and why OL-C2-R2 recovered prompts and replies from `vector_db` as well as `webui.db-wal`.
- Deleting the chat does not remove the per-file collections, so the leaked copy stays in a **live, allocated file** in both C1 and C2.
