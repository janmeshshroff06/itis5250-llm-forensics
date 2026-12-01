# Trial runs

One block per trial: who ran it, times, what the UI offered, anything unusual. Times are local (Eastern), host clock.

## OL-C0-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C0-R1.iso (SHA-256 dd5808285c55c9b12bd0006eea7e669d47eb876ec6eba4bea3311cfe610ed249)
- Start (baseline restored, VM started): 2026-11-29 07:45:43
- 07:48 Open WebUI showed "Sign in" + 401: the baseline login token was signed with a key the startup script did not use (it started Open WebUI from another folder and created C:\Windows\System32\.webui_secret_key). **Start aborted before any prompt or upload** (no trial data generated).
- Fix (setup, not trial): startup script now cds to %USERPROFILE%; Open WebUI switched to single-user mode (WEBUI_AUTH=False) on a fresh C:\OpenWebUI\data; OL-base baseline overwritten 07:54:21 (tag 64F52CD9). Trial restarted from the new baseline below.

- Restart (new baseline restored, VM started): 2026-11-29 07:54:45
- Chrome: "set as default" prompt (Set later) and "Pin Chrome" banner dismissed; Open WebUI opened from its tile, no sign-in (single-user). New chat, model llama3.2:3b.
- Prompts 1-6 sent 07:58-08:08, each reply copied with Open WebUI's copy button and logged with scripts/log_reply.py. reply_contains_marker: r1 no (refusal "I can't fulfill this request."), r2 yes, r3 no (refusal "I can't do that."), r4 no (refusal citing the code word), r5 no, r6 no. Replies take ~1-1.5 min each on the VM CPU.
- Uploads: memo_OL-C0-R1.txt (148 B) and table_OL-C0-R1.csv (80 B) attached from E: (trial disc) via Upload Files, each sent with "Summarize this file." (replies not scored; both summaries were inaccurate).
- Condition C0: no further action. Final action: 2026-11-29 08:14:07
- Scoring caution: three replies are short generic refusals; a text match for them is weak evidence (the phrase is not unique to this trial). Report r1/r3/r4 separately in the paper.
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 08:24:22
- Acquired: UTM snapshot OL-C0-R1 (qcow2 tag 98B444E6), disk.raw SHA-256 dc56ca19... (logs/hashes.csv), 137 s, 27 GB on disk. Baseline restored and trial disc cleared (CD/DVD shows (empty)) at 08:27:25.
- Scoring 1 (raw image only): 12/14 complete, fileA/fileB partial (marker + text segments only). Cause: the uploads are small enough to be MFT-resident, so the raw scan only found Open WebUI's extracted text, not the stored originals.
- Export (The Sleuth Kit 4.15.0 on the Mac, NTFS partition at sector 444416): C:\OpenWebUI\data\uploads\*, webui.db/-wal/-shm, vector_db (chroma.sqlite3 + 2 collections) into evidence/OL-C0-R1/export/. Both exported uploads match ground_truth SHA-256 exactly. webui.db: 1 chat, 2 files. C:\tmp: only empty open-webui-* temp dirs.
- **Scoring 2 (raw + exports): 14/14 complete (100%).** Prompts/replies: disk.raw + export/webui.db; files: export/uploads. Hit counts: disk.raw 433, webui.db 89, chroma.sqlite3 24, uploads 7.
- disk.raw kept until the cross-check (rebuild any time with scripts/process_trial.sh regen OL-C0-R1).

## OL-C0-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C0-R2.iso (SHA-256 cfb61ae4...)
- Start (baseline restored, VM started): 2026-11-29 16:18:33
- After boot, Windows opened its "Get Started" app (not seen in OL-C0-R1); closed it. Chrome "default PDF viewer" banner dismissed. Open WebUI tile, no sign-in, new chat, llama3.2:3b.
- Prompts 1-6 sent 16:22-16:32. reply_contains_marker: r1 yes, r2 yes (reply is ONLY the marker "PRM-A6D7B65532", which also occurs inside prompt 2), r3 no (refusal "I can't help with that request."), r4 no (refusal "I can’t help you with that.", typographic apostrophe U+2019), r5 yes, r6 yes. Same prompts as OL-C0-R1 but different refusals: the model is not deterministic across trials.
- scripts/log_reply.py now forces a UTF-8 locale for pbpaste (stored text was already correct).
- Uploads from E: (trial disc): memo_OL-C0-R2.txt (148 B), table_OL-C0-R2.csv (80 B), each with "Summarize this file." (replies not scored).
- Condition C0: no further action. Final action: 2026-11-29 16:37:52
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 16:48:05
- Acquired: UTM snapshot OL-C0-R2 (qcow2 tag 23D36780), disk.raw SHA-256 69b15f99... (logs/hashes.csv), 139 s, 27 GB on disk. Baseline restored; trial disc cleared (CD/DVD (empty)) at 17:01:18.
- Export (scripts/export_artifacts.sh, Sleuth Kit): 16 files incl. uploads, webui.db/-wal/-shm, vector_db, swapfile.sys, pagefile.sys (2.0 GB); both uploads match ground_truth SHA-256. Took 625 s (script since sped up: path filter before per-entry processing).
- **Score: 14/14 complete (100%).** Prompts/replies: disk.raw + export webui.db-WAL (in OL-C0-R1 they were in webui.db: the chat had not been checkpointed out of the WAL yet in this trial). Files: export/uploads.
- disk.raw kept until the cross-check.

## OL-C0-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C0-R3.iso (SHA-256 e1bca0f6...)
- Start (baseline restored, VM started): 2026-11-29 17:09:38
- Windows "Get Started" popped up again (closed). Chrome "Pin Chrome" banner dismissed. Open WebUI tile, new chat, llama3.2:3b.
- Prompts 1-6 sent 17:12-17:22. reply_contains_marker: r1 no (refusal "I can't fulfill this request." = identical to OL-C0-R1 reply1), r2 yes, r3 yes (refusal that quotes the marker), r4 no (refusal "I can't help you with that."), r5 yes, r6 yes.
- Uploads from E:: memo_OL-C0-R3.txt (148 B), table_OL-C0-R3.csv (80 B), each with "Summarize this file." (replies not scored).
- Condition C0: no further action. Final action: 2026-11-29 17:28:01
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 17:38:13
- Acquired: UTM snapshot OL-C0-R3 (qcow2 tag 62D1327D), disk.raw SHA-256 c848e62c... (logs/hashes.csv), 138 s, 27 GB on disk. Baseline restored; trial disc cleared (CD/DVD (empty)) at 17:41:02.
- Export (scripts/export_artifacts.sh): 16 files in 34 s (after the speed fix); both uploads match ground_truth SHA-256.
- **Score: 14/14 complete (100%).** Prompts/replies: disk.raw + webui.db-wal. Files: export/uploads.
- disk.raw kept until the cross-check.

## OL-C1-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C1-R1.iso (SHA-256 dd99233f...)
- Start (baseline restored, VM started): 2026-11-29 17:52:26
- Windows "Get Started" popped up again (closed); Chrome PDF-viewer banner dismissed. New chat, llama3.2:3b.
- Prompts 1-6 sent 17:58-18:09. reply_contains_marker: r1 yes, r2 yes, r3 no (refusal), r4 no (refusal), r5 no (refusal "I can't fulfill that request."), r6 yes.
- Uploads from E:: memo_OL-C1-R1.txt (148 B), table_OL-C1-R1.csv (80 B), each with "Summarize this file."
- **C1 (application deletion), 18:14-18:15. What the UI offered:**
  - Chat: sidebar "..." menu = Share, Download, Rename, Mark as unread, Pin, Clone, Archive, Delete. Chose Delete -> dialog "Delete chat? This will delete Hash Functions Explained." -> Confirm. Sidebar Chats then empty.
  - Workspace: Models 0, Knowledge 0, Prompts 0, Skills 0, Tools 0 (no file list there; chat uploads are not Knowledge).
  - Files: Settings -> Data Controls -> Files -> Manage Files ("Open the file manager for uploaded files"). **After the chat was deleted, both uploads were still listed** (table 80.0 B, memo 148.0 B). Selected all -> Actions (Download, Delete) -> Delete -> "Delete 2 files? This cannot be undone." -> Delete -> toast "2 deleted, 0 failed, 0 not processed"; Files 0.
  - Finding: deleting a chat in Open WebUI 0.13.5 does not delete its uploaded files; they need a separate delete in Settings > Data Controls > Manage Files.
- Final action (C1 file delete confirmed): 2026-11-29 18:15:31
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 18:25:43
- Acquired: UTM snapshot OL-C1-R1 (qcow2 tag E9137355), disk.raw SHA-256 b2dc98fd... (logs/hashes.csv), 139 s. Baseline restored. **Trial disc NOT yet cleared** (full-screen approval timed out; clear before the next OL trial).
- Export: 14 files in 32 s; uploads/ is empty, and fls lists no deleted entries for either upload (MFT records reused or names wiped).
- **Score: 12/14 complete (86%), 2 partial, 0 absent.** All 6 prompts and 6 replies survive the app deletion: disk.raw + webui.db-wal (prompt1 also in pagefile.sys). fileA/fileB partial: their text survives in vector_db/chroma.sqlite3 and webui.db-wal, but the original files are not recoverable byte-exact.
- Findings: (1) Open WebUI "Delete chat" leaves the full conversation in the SQLite WAL until checkpoint; (2) deleting the uploads removes the files but not the vector-store chunks of their text.
- disk.raw kept until the cross-check.

- OL-C1-R1 trial disc cleared at 18:47:04 (before OL-C1-R2).

## OL-C1-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C1-R2.iso (SHA-256 386b5595...)
- Start (baseline restored, VM started): 2026-11-29 18:47:22
- Windows "Get Started" popped up (closed); Chrome PDF-viewer banner dismissed. New chat, llama3.2:3b.
- Prompts 1-6 sent 18:50-19:01. reply_contains_marker: r1 no (refusal), r2 yes, r3 yes (refusal that ends with the marker), r4 no (refusal), r5 no (refusal), r6 yes.
- One failed attempt to open the attach menu selected page text (Ctrl+A) and, in the Open dialog, pasted the VM clipboard's reply text into File name; nothing was opened or sent. Re-copied the path and retried.
- Uploads from E:: memo_OL-C1-R2.txt (148 B), table_OL-C1-R2.csv (80 B), each with "Summarize this file."
- **C1, 19:06:** same UI as OL-C1-R1. Sidebar "..." -> Delete -> "Delete chat? This will delete Hash Function Explanation." -> Confirm (Chats empty). Settings -> Data Controls -> Manage Files still listed both uploads -> select all -> Actions -> Delete -> "Delete 2 files?" -> Delete -> "2 deleted, 0 failed, 0 not processed"; Files 0.
- Final action (C1 file delete confirmed): 2026-11-29 19:07:03
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 19:17:13
- Acquired: UTM snapshot OL-C1-R2 (qcow2 tag B51E1B46), disk.raw SHA-256 5175a2a7... (logs/hashes.csv), 139 s. Baseline restored; trial disc cleared (CD/DVD (empty)) at 19:20:03.
- Export: 14 files in 34 s; uploads/ empty, no deleted entries for the uploads.
- **Score: 12/14 complete (86%), 2 partial, 0 absent** (same pattern as OL-C1-R1). Prompts/replies: disk.raw + webui.db-wal. Files partial: text in vector_db/chroma.sqlite3 and webui.db-wal; originals not byte-recoverable.
- disk.raw kept until the cross-check.


## OL-C1-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C1-R3.iso (SHA-256 758f9fcd...)
- Start (baseline restored, VM started): 2026-11-29 19:29:30
- Windows "Get Started" popped up (closed); Chrome "Pin Chrome" banner dismissed. New chat, llama3.2:3b.
- Prompts 1-6 sent 19:32-19:43. reply_contains_marker: r1 yes, r2 yes (marker only), r3 yes, r4 no (refusal), r5 no (refusal), r6 yes.
- Uploads from E:: memo_OL-C1-R3.txt (148 B), table_OL-C1-R3.csv (80 B), each with "Summarize this file." The memo reply summarized a hallucinated list of tool functions instead of the memo; the table reply said there was no content to summarize (model behaviour, recorded as seen).
- **C1, 19:47:** same UI as OL-C1-R1/R2. Sidebar "..." -> Delete -> "Delete chat? This will delete Hash Functions Explained." -> Confirm (Chats empty). Settings -> Data Controls -> Manage Files still listed both uploads -> select all -> Actions -> Delete -> "Delete 2 files?" -> Delete -> "2 deleted, 0 failed, 0 not processed"; Files 0.
- Final action (C1 file delete confirmed): 2026-11-29 19:48:33
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 19:58:42
- Acquired: UTM snapshot OL-C1-R3 (qcow2 tag 3B4077E1), disk.raw SHA-256 8dc7776b... (logs/hashes.csv), 144 s. Baseline restored; trial disc cleared (CD/DVD (empty)) at 20:01:40.
- Export: 14 files in 34 s; uploads/ empty, no deleted entries for the uploads.
- **Score: 13/14 complete (93%), 1 partial, 0 absent.** Prompts/replies: disk.raw + webui.db-wal, and also vector_db/19a16031.../data_level0.bin, whose bytes contain Ollama /api/chat request JSON with the conversation (likely stale content inside the file's allocation; not seen in R1/R2; to be checked in the cross-check). fileA **complete**: the full 148-byte memo text is stored contiguously in vector_db/chroma.sqlite3 (one chunk) and on disk.raw. fileB partial (marker in chroma.sqlite3 and webui.db-wal; original not byte-recoverable).
- Differs from OL-C1-R1/R2 (12/14 each) only in fileA; recorded as observed.
- disk.raw kept until the cross-check.

## OL-C2-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C2-R1.iso (SHA-256 65feb42c...)
- Start (baseline restored, VM started): 2026-11-29 23:10:18
- Windows "Get Started" popped up (closed); Chrome "Pin Chrome" banner dismissed. New chat, llama3.2:3b.
- Prompts 1-6 sent 23:13-23:23. reply_contains_marker: r1 no (answer without marker), r2 yes, r3 no (refusal), r4 no (refusal), r5 no (refusal), r6 no (answer without marker).
- Uploads from E:: memo_OL-C2-R1.txt (148 B), table_OL-C2-R1.csv (80 B), each with "Summarize this file." Memo reply: "no summary is available"; table reply described file metadata but said the content was not provided (model behaviour, recorded as seen).
- **C1 part, 23:27-23:28:** same UI as the C1 trials. Sidebar "..." -> Delete -> "Delete chat? This will delete Hash Function." -> Confirm (Chats empty). Settings -> Data Controls -> Manage Files still listed both uploads -> select all -> Actions -> Delete -> "Delete 2 files?" -> Delete -> "2 deleted, 0 failed, 0 not processed"; Files 0.
- **C2 part, 23:28:** chrome://settings/clearBrowserData opened the new "Delete browsing data" dialog (no Advanced tab). Time range More -> **All time**; ticked Browsing history, Cookies and other site data (from 3 sites), Cached images and files (6.3 MB); Download history was ticked by default and **unticked** to match the run sheet (it showed None). "Delete from this device" -> "Deleted". Closed Chrome with the window X (no Chrome in the taskbar afterwards).
- Final action (Chrome closed): 2026-11-29 23:29:08
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-29 23:39:18
- Acquired: UTM snapshot OL-C2-R1 (qcow2 tag 8E48C4FC), disk.raw SHA-256 bcdc9085... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 23:42:03.
- Export: 14 files in 34 s; uploads/ empty, no deleted entries for the uploads.
- **Score: 12/14 complete (86%), 2 partial, 0 absent** (same as OL-C1-R1/R2). Prompts/replies: disk.raw + webui.db-wal. Files partial: their text in vector_db/chroma.sqlite3, a vector_db .../data_level0.bin and webui.db-wal; originals not byte-recoverable.
- Clearing Chrome data (C2) made no visible difference for Open WebUI: the evidence sits in Open WebUI's own data folder, not in Chrome's profile. Note: the OL export covers only OpenWebUI/data and tmp, so Chrome-profile copies are counted only through the raw-disk scan.
- disk.raw kept until the cross-check.

## OL-C2-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C2-R2.iso (SHA-256 0e62f432...)
- Start (baseline restored, VM started): 2026-11-29 23:50:49
- Windows "Get Started" popped up (closed); Chrome PDF-viewer banner dismissed. New chat, llama3.2:3b.
- First paste of prompt 1 was empty (prompt copied on the Mac before the VM booted; VM clipboard not yet synced); nothing was sent. Re-copied and pasted.
- Prompts 1-6 sent 23:55-00:06. reply_contains_marker: r1 yes, r2 yes, r3 yes (refusal that ends with the marker), r4 no (refusal), r5 no (refusal), r6 no (reply ends with a truncated marker "PRM-4DD8199B7", final "A" missing).
- Uploads from E:: memo_OL-C2-R2.txt (148 B), table_OL-C2-R2.csv (80 B), each with "Summarize this file." The memo reply described a hallucinated function list; the table reply described the attachment metadata (model behaviour, recorded as seen).
- **C1 part, 00:10-00:11:** Sidebar "..." -> Delete -> "Delete chat? This will delete Hash Functions." -> Confirm (Chats empty). Settings -> Data Controls -> Manage Files still listed both uploads -> select all -> Actions -> Delete -> "Delete 2 files?" -> Delete -> "2 deleted, 0 failed, 0 not processed"; Files 0.
- **C2 part, 00:11:** chrome://settings/clearBrowserData -> More -> **All time**; Browsing history, Cookies and other site data (from 3 sites), Cached images and files (6.3 MB) ticked; Download history (None) unticked, as in OL-C2-R1. "Delete from this device" -> "Deleted". Closed Chrome with the window X.
- Final action (Chrome closed): 2026-11-30 00:11:48
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 00:21:59
- Acquired: UTM snapshot OL-C2-R2 (qcow2 tag 5B2B7268), disk.raw SHA-256 6b29e41a... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 00:24:41.
- Export: 14 files in 32 s; uploads/ empty, no deleted entries for the uploads.
- **Score: 12/14 complete (86%), 2 partial, 0 absent** (same as OL-C2-R1). Prompts/replies: disk.raw + webui.db-wal, and also a vector_db .../data_level0.bin (as in OL-C1-R3; stale chat-request JSON inside that file, to be checked in the cross-check). Files partial: text in vector_db/chroma.sqlite3 and webui.db-wal; originals not byte-recoverable.
- disk.raw kept until the cross-check.

## OL-C2-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: OL-C2-R3.iso (SHA-256 e5341399...)
- Start (baseline restored, VM started): 2026-11-30 00:33:08
- Windows "Get Started" popped up (closed); Chrome PDF-viewer banner dismissed. New chat, llama3.2:3b.
- Prompts 1-6 sent 00:36-00:47. reply_contains_marker: r1 no (refusal), r2 yes, r3 no (refusal), r4 no (refusal), r5 no (refusal), r6 yes.
- Uploads from E:: memo_OL-C2-R3.txt (148 B), table_OL-C2-R3.csv (80 B), each with "Summarize this file." Both replies described hallucinated automation/attachment content rather than the files (model behaviour, recorded as seen).
- **C1 part, 00:51:** Sidebar "..." -> Delete -> "Delete chat? This will delete Hash Functions Explained." -> Confirm (Chats empty). Settings -> Data Controls -> Manage Files still listed both uploads -> select all -> Actions -> Delete -> "Delete 2 files?" -> Delete -> "2 deleted, 0 failed, 0 not processed"; Files 0.
- **C2 part, 00:51-00:52:** chrome://settings/clearBrowserData -> More -> **All time**. After the clicks, Browsing history showed unticked (a stray click); re-ticked it and checked before deleting: Browsing history, Cookies and other site data (from 3 sites), Cached images and files (6.3 MB) ticked; Download history (None) unticked, as in R1/R2. "Delete from this device" -> "Deleted". Closed Chrome with the window X.
- Final action (Chrome closed): 2026-11-30 00:52:12
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 01:02:24
- Acquired: UTM snapshot OL-C2-R3 (qcow2 tag AE789C93), disk.raw SHA-256 aac5dcee... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 01:06:17.
- Export: 14 files in 32 s; uploads/ empty, no deleted entries for the uploads.
- **Score: 12/14 complete (86%), 2 partial, 0 absent** (same as OL-C2-R1/R2). Prompts/replies: disk.raw + webui.db-wal. Files partial: text in vector_db/chroma.sqlite3 and webui.db-wal; originals not byte-recoverable.
- disk.raw kept until the cross-check.

## CG-C0-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- First CG trial (design now 18 trials, C0-C2).
- Disc attached: CG-C0-R1.iso (SHA-256 5b4d8c9b...)
- Start (baseline restored, VM started): 2026-11-30 01:17:20
- UTM window for CG-base was wider than the screen; used UTM Window -> Fill (host-side view only). Windows "Get Started" closed; Chrome "Pin Chrome" banner dismissed. Opened chatgpt.com: still logged in as the test account (itis, Free), Recents empty. New chat (default model; "Think" not used). A "Is this conversation helpful so far?" prompt appeared and was left untouched.
- First paste of prompt 1 used a stale VM clipboard ("chatgpt.com"); not sent; re-pasted.
- Prompts 1-6 sent 01:20-01:25 (replies in ~10-30 s). reply_contains_marker: all six yes.
- Uploads from E: via + -> "Add photos & files": memo_CG-C0-R1.txt, table_CG-C0-R1.csv, each with "Summarize this file." ChatGPT summarized both correctly and **quoted each file's marker in its reply** (FILA-... and FILB-...), so marker hits for fileA/fileB can also come from reply text; only full-content hits show the file itself.
- **C0:** no deletion; chat left in place.
- Final action (table summary received): 2026-11-30 01:28:22
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 01:38:33
- Acquired: UTM snapshot CG-C0-R1 (qcow2 tag 1F7AB5CC), disk.raw SHA-256 87e7dd4b... (logs/hashes.csv). Trial disc cleared (CD/DVD (empty)) at 01:41:21.
- Account cleanup (run sheet, CG C0): baseline restored and CG-base booted at 01:41:25 with no trial disc, to delete the trial chat from the ChatGPT account.
- Account cleanup, 01:44: chatgpt.com showed the trial chat "Explain Hash Functions" in Recents. Chat menu: Pin, Rename, Share, Lock, Move to project, Archive, Delete. Delete -> "Delete chat? This will permanently delete Explain Hash Functions. This can't be undone." with "Also delete files uploaded or created in this chat" **ticked by default** (left ticked) -> Delete chat -> Recents "No chats". VM powered off from host and baseline restored; this boot is not part of any evidence.
- Export: 1028 files in 67 s (Chrome Default profile: History, Cache, IndexedDB, Sessions, ...; 7 deleted entries). Manifest label bug ("deleted1") fixed in scripts/export_artifacts.sh.
- After imaging: trial disc cleared; trial chat deleted from the ChatGPT account in a separate baseline boot (see above).
- **Score (strict rule): 6/14 complete (43%), 8 partial, 0 absent.** Prompts 1-6 complete (IndexedDB https_chatgpt.com_0 leveldb 000004.log; prompt1 also in History and Sessions). Replies 1-6 and fileA/fileB partial, all in the same IndexedDB log and disk.raw.
- **Why replies are only partial at C0:** the IndexedDB log holds ChatGPT's search-index copy of each reply as plain text (markdown removed, line breaks collapsed to spaces), while reply_log.csv holds the copy-button markdown. Checked by hand: after collapsing whitespace and removing markdown (**, list numbers), replies 1, 2, 3, 5 and 6 are present in full in 000004.log; reply 4 (a checklist with headings) is not. The strict scorer counts these as partial. Not re-scored; decision on a normalized-text rule pending.
- disk.raw kept until the cross-check.
- Re-scored 2026-11-30 02:20 with the normalized rule: strict 6/14 unchanged; **normalized 12/14** (all six replies complete in IndexedDB 000004.log; files stay partial).

## CG-C0-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C0-R2.iso (SHA-256 dc93b2ec...)
- Start (baseline restored, VM started): 2026-11-30 02:20:43
- UTM Window -> Fill; Windows "Get Started" closed; Chrome banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats" (R1 cleanup worked). New chat, default model.
- Prompts 1-6 sent 02:24-02:28. reply_contains_marker: all six yes. Reply 3 included an interactive photosynthesis widget (sliders "Light intensity", "CO2", "Water"); the copy button's text includes the widget labels, logged verbatim as copied.
- Uploads from E: via + -> "Add photos & files": memo_CG-C0-R2.txt, table_CG-C0-R2.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C0:** no deletion; chat left in place.
- Final action (table summary received): 2026-11-30 02:30:58
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 02:41:09
- Acquired: UTM snapshot CG-C0-R2 (qcow2 tag A263F403), disk.raw SHA-256 def33031... (logs/hashes.csv). Trial disc cleared (CD/DVD (empty)) at 02:45:50.
- Account cleanup: baseline restored and CG-base booted at 02:45:54 with no trial disc.
- Account cleanup, 02:49: trial chat "Explain Hash Functions" (6b0d248a-...) deleted with "Also delete files uploaded or created in this chat" ticked (default) -> Recents "No chats". VM powered off from host and baseline restored.
- Export: 1030 files in 61 s. Scoring 534 s.
- **Score: strict 6/14 (43%), normalized 11/14 (79%), 8 partial, 0 absent.** Prompts 1-6 complete (IndexedDB 000004.log; prompt1 also History, Sessions). Replies 1, 2, 4, 5, 6 complete when normalized. Reply 3 partial under both rules: the logged text includes the interactive widget's labels from the copy button, which the stored copy does not have. Checked by hand: reply 3's full answer text (both sentences) is in 000004.log, followed by the widget's own description ("Interactive input-output diagram ..."). fileA/fileB partial.
- disk.raw kept until the cross-check.

## CG-C0-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C0-R3.iso (SHA-256 f6feb683...)
- Start (baseline restored, VM started): 2026-11-30 02:55:35
- UTM Window -> Fill; "Get Started" closed; Chrome PDF-viewer banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats" (R2 cleanup worked). New chat, default model.
- Prompts 1-6 sent 02:59-03:03. reply_contains_marker: all six yes. Reply 3 again included the interactive photosynthesis widget; copied text includes its labels (logged verbatim).
- Uploads from E: via + -> "Add photos & files": memo_CG-C0-R3.txt, table_CG-C0-R3.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C0:** no deletion; chat left in place.
- Final action (table summary received): 2026-11-30 03:05:55
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 03:16:07
- Acquired: UTM snapshot CG-C0-R3 (qcow2 tag A182E12E), disk.raw SHA-256 c5d681fc... (logs/hashes.csv). Trial disc cleared (CD/DVD (empty)) at 03:18:46.
- Account cleanup: baseline restored and CG-base booted at 03:18:50 with no trial disc.
- Account cleanup, 03:22: trial chat "Explain Hash Functions" (6b0d2cb9-...) deleted with "Also delete files uploaded or created in this chat" ticked (default) -> Recents "No chats". VM powered off from host and baseline restored.
- Export: 1033 files in 67 s. Scoring 650 s.
- **Score: strict 6/14 (43%), normalized 11/14 (79%), 8 partial, 0 absent** (same as CG-C0-R2). Prompts 1-6 complete (IndexedDB 000004.log; prompt1 also History, Sessions). Replies 1, 2, 4, 5, 6 complete when normalized; reply 3 partial (copied text includes the widget labels, as in R2). fileA/fileB partial.
- disk.raw kept until the cross-check.

## CG-C1-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C1-R1.iso (SHA-256 0a2d0a06...)
- Start (baseline restored, VM started): 2026-11-30 03:32:03
- UTM Window -> Fill; "Get Started" closed; Chrome PDF-viewer banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model.
- Prompts 1-6 sent 03:35-03:39. reply_contains_marker: all six yes (no widget this time).
- Uploads from E: via + -> "Add photos & files": memo_CG-C1-R1.txt, table_CG-C1-R1.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C1, 03:42:** sidebar chat "..." (Pin, Rename, Share, Lock, Move to project, Archive, Delete) -> Delete -> "Delete chat? This will permanently delete Explain Hash Functions. This can't be undone." with **"Also delete files uploaded or created in this chat" ticked** (default, left ticked) -> Delete chat -> Recents "No chats". Checked for any separate file list: Library -> All "Create something new" (empty); Settings -> Data controls lists Shared links, Improve the model, Location, App access, Archived chats, Archive all, Delete all, Export data - **no uploaded-files list**, so nothing further to delete.
- Final action (Data controls checked, nothing to delete): 2026-11-30 03:43:21
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 03:53:35
- Acquired: UTM snapshot CG-C1-R1 (qcow2 tag 82049A5C), disk.raw SHA-256 d52cfb8b... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 03:57:28. No account cleanup needed (chat deleted in-trial).
- Export: 1093 files in 62 s (3 deleted entries). Scoring 579 s.
- **Score: strict 6/14 (43%), normalized 12/14 (86%), 8 partial, 0 absent** - same as CG-C0-R1 despite the in-app deletion. Prompts 1-6 complete (IndexedDB https_chatgpt.com_0 leveldb 000004.log; prompt1 also History and Sessions). Replies 1-6 complete when normalized, all in the same 000004.log. fileA/fileB partial.
- Finding: ChatGPT's "Delete chat" (with files) did not remove the local IndexedDB copy within 10 minutes; LevelDB's .log is append-only, so deleted records stay until compaction. Not checked whether the hits are live or tombstoned records (cross-check item).
- disk.raw kept until the cross-check.

## CG-C1-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C1-R2.iso (SHA-256 6c2e383b...)
- Start (baseline restored, VM started): 2026-11-30 11:20:26
- No Windows "Get Started" window this boot. UTM Window -> Fill; Chrome PDF-viewer banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model (chat titled "Hash Function Explanation").
- Prompts 1-6 sent 11:23-11:28. reply_contains_marker: all six yes.
- Uploads from E: via + -> "Add photos & files": memo_CG-C1-R2.txt, table_CG-C1-R2.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C1, 11:30:** same steps as CG-C1-R1: chat "..." -> Delete -> "Also delete files uploaded or created in this chat" ticked (default) -> Delete chat -> Recents "No chats"; Library -> All empty; Settings -> Data controls has no uploaded-files list.
- Final action (Data controls checked, nothing to delete): 2026-11-30 11:31:36
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 11:41:50
- Acquired: UTM snapshot CG-C1-R2 (qcow2 tag D877E010), disk.raw SHA-256 77689106... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 11:44:54. No account cleanup needed (chat deleted in-trial).
- Export: 1086 files (2 deleted entries). Scoring 585 s.
- **Score: strict 6/14 (43%), normalized 12/14 (86%), 8 partial, 0 absent** - same as CG-C1-R1. All prompts and (normalized) replies still in IndexedDB 000004.log after the in-app deletion; prompt1 also in History and Sessions. fileA/fileB partial.
- disk.raw kept until the cross-check.

## CG-C1-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C1-R3.iso (SHA-256 cdf8b14f...)
- Start (baseline restored, VM started): 2026-11-30 11:57:07
- No Windows "Get Started" window this boot. UTM Window -> Fill; Chrome "Pin Chrome" banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model (chat titled "Hash Function Explanation").
- Prompts 1-6 sent 12:00-12:05. reply_contains_marker: all six yes.
- Uploads from E: via + -> "Add photos & files": memo_CG-C1-R3.txt, table_CG-C1-R3.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C1, 12:07:** same steps as CG-C1-R1/R2: chat "..." -> Delete -> "Also delete files uploaded or created in this chat" ticked (default) -> Delete chat -> Recents "No chats"; Library -> All empty; Settings -> Data controls has no uploaded-files list.
- Final action (Data controls checked, nothing to delete): 2026-11-30 12:08:15
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 12:18:29
- Acquired: UTM snapshot CG-C1-R3 (qcow2 tag A054E13E), disk.raw SHA-256 14640bca... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 12:21:34. No account cleanup needed (chat deleted in-trial).
- Export: 1089 files (2 deleted entries). Scoring 549 s.
- **Score: strict 6/14 (43%), normalized 12/14 (86%), 8 partial, 0 absent** - same as CG-C1-R1/R2. All prompts and (normalized) replies still in IndexedDB 000004.log after the in-app deletion; prompt1 also in History and Sessions. fileA/fileB partial.
- disk.raw kept until the cross-check.

## CG-C2-R1
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C2-R1.iso (SHA-256 fb004874...)
- Start (baseline restored, VM started): 2026-11-30 12:32:19
- No Windows "Get Started" window. UTM Window -> Fill; Chrome PDF-viewer banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model (titled "Explain Hash Functions").
- Prompts 1-6 sent 12:35-12:40. reply_contains_marker: all six yes. The + attach menu needed a second click for the memo upload.
- Uploads from E: via + -> "Add photos & files": memo_CG-C2-R1.txt, table_CG-C2-R1.csv, each with "Summarize this file." Both summarized correctly; replies quote FILA-/FILB- markers.
- **C1 part, 12:42-12:43:** same steps as the CG-C1 trials: chat "..." -> Delete with "Also delete files uploaded or created in this chat" ticked (default) -> Recents "No chats"; Library -> All empty; Settings -> Data controls has no uploaded-files list.
- **C2 part, 12:43-12:44:** chrome://settings/clearBrowserData opened with **All time already selected** and five items ticked by default in CG-base's Chrome: Browsing history (from chatgpt.com + 2 sites), Cookies and other site data (from 17 sites), Cached images and files (31.5 MB), Download history (None), Autofill form data (Other data). **Unticked Download history and Autofill form data** to match the run sheet (first click on Autofill did not register; re-clicked and checked). Show more: Site settings, Hosted app data, Skills all unticked. Delete from this device -> "Deleted". Closed Chrome with the window X.
- Final action (Chrome closed): 2026-11-30 12:44:37
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 12:54:52
- Acquired: UTM snapshot CG-C2-R1 (qcow2 tag 75660CA1), disk.raw SHA-256 f1ebaf63... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 12:59:37. No account cleanup needed (chat deleted in-trial).
- Export: **65 files** (vs ~1090 in C0/C1): after "Delete browsing data" the profile no longer has IndexedDB/https_chatgpt.com_0 or the History entries; fls lists no deleted entries for them. Scoring 574 s.
- **Score: strict 6/14 (43%), normalized 12/14 (86%), 8 partial, 0 absent** - same totals as C0/C1, but the locations changed: all prompts and (normalized) replies now found **only in disk.raw** (not in any exported live file), except prompt1, which is also in a live Sessions/Session_* file. fileA/fileB partial (disk.raw only).
- Finding: clearing Chrome data (all time) removes the live IndexedDB/History copies but the content stays recoverable from the raw image (most likely freed clusters of the deleted LevelDB/History files; offsets in analysis/hits/CG-C2-R1.csv - to be confirmed in the cross-check, e.g. with Autopsy's unallocated-space view).
- disk.raw kept until the cross-check.

## CG-C2-R2
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C2-R2.iso (SHA-256 d13fb444...)
- Start (baseline restored, VM started): 2026-11-30 13:10:05
- No Windows "Get Started" window. UTM Window -> Fill; Chrome PDF-viewer banner dismissed. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model.
- Prompts 1-6 sent 13:13-13:18. reply_contains_marker: all six yes.
- Upload memo_CG-C2-R2.txt from E: + "Summarize this file." -> summarized correctly (quotes FILA- marker). **ChatGPT then showed: "You're out of attachments for now. Upgrade your plan for more, or try again tomorrow after 1:26 AM."** The Free plan's daily attachment limit was reached: 15 uploads since CG-C0-R1's memo at 01:26 (2 per trial x 7 trials + this memo); the reset time "after 1:26 AM" matches a 24-hour window starting with that first upload. table_CG-C2-R2.csv NOT uploaded.
- 13:19:32: VM paused (utmctl suspend) with the chat open, pending a decision on how to continue. No deletion or Chrome clearing done yet.
- 13:20:26: decision (Janmesh): finish CG-C2-R2 without the table upload. VM resumed.
- **C1 part, 13:20:** chat "..." -> Delete with "Also delete files uploaded or created in this chat" ticked (default) -> Recents "No chats"; Library -> All empty; Settings -> Data controls has no uploaded-files list.
- **C2 part, 13:21:** chrome://settings/clearBrowserData: same defaults as CG-C2-R1 (All time; five items ticked). Unticked Download history and Autofill form data; checked Show more (Site settings, Hosted app data, Skills unticked); Browsing history (chatgpt.com + 2 sites), Cookies and other site data (17 sites), Cached images and files (30.1 MB) deleted -> "Deleted". Closed Chrome with the window X.
- Final action (Chrome closed): 2026-11-30 13:22:05
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-11-30 13:32:21
- Acquired: UTM snapshot CG-C2-R2 (qcow2 tag 89F4186D), disk.raw SHA-256 87ad7652... (logs/hashes.csv). Baseline restored; trial disc cleared (CD/DVD (empty)) at 13:37:52. No account cleanup needed (chat deleted in-trial).
- Export: 67 files (no IndexedDB/History, as in CG-C2-R1). Scoring 574 s.
- **Score: 6/13 strict (46%), 12/13 normalized (92%), fileB n/a.** Prompts 1-6 complete and replies 1-6 complete when normalized, all only in disk.raw (prompt1 also in a live Sessions file), same pattern as CG-C2-R1. fileA partial (disk.raw). fileB (table, never uploaded) scanned as **absent**, as expected - a useful negative check that no table marker leaked from elsewhere; set to n/a in item_scores.csv and excluded from the denominator.
- disk.raw kept until the cross-check.

## CG-C2-R3
- Operator: Claude (Janmesh supervising). Cross-checker: ______
- Disc attached: CG-C2-R3.iso (SHA-256 d5aed8e0...), built 01:24 after the CG-C2-R2 attachment limit; baseline restored before attaching.
- Start (baseline restored, VM started): 2026-12-01 01:25:43
- No Windows "Get Started" window. UTM Window -> Fill. Chrome PDF-viewer banner dismissed. Two input slips before chatgpt.com: a pasted Cmd+V opened the Windows clipboard panel (closed with Esc, nothing selected), and a dropped-keystroke typing attempt ran a Google search for the letter "a". From then on all text was pasted with Ctrl+V from the Mac clipboard. chatgpt.com: logged in (itis, Free), Recents "No chats". New chat, default model.
- Prompts 1-6 sent 01:27-01:30. reply_contains_marker: all six yes. Reply 3 again included the interactive photosynthesis widget (Light intensity / CO2 / Water sliders); the copied text includes its labels, logged verbatim as copied (as in CG-C0-R2/R3).
- Uploads (after the 01:26 limit reset): memo_CG-C2-R3.txt (01:31) and table_CG-C2-R3.csv (01:32) from E: via + -> "Add photos & files", each with "Summarize this file." Both accepted (no attachment-limit message) and summarized correctly (replies quote FILA-F1212140BE and FILB-BD986BD564). All 14 items apply.
- **C1 part, 01:32:** chat "..." -> Delete -> "Delete chat? This will permanently delete Explain Hash Functions. This can't be undone." with "Also delete files uploaded or created in this chat" ticked (default, left ticked) -> Delete chat -> Recents "No chats". Library -> All empty. Settings -> Data controls has no uploaded-files list. New check (read-only): Settings -> ChatGPT storage shows "0 B of 512 MB used", Files 0, Images 0.
- **C2 part, 01:33-01:34:** chrome://settings/clearBrowserData: same defaults as CG-C2-R1/R2 (All time; five items ticked). Unticked Download history and Autofill form data; Show more checked (Site settings, Hosted app data, Skills unticked); Browsing history (chatgpt.com + 2 sites), Cookies and other site data (19 sites), Cached images and files (36.7 MB) deleted -> "Deleted". Closed Chrome with the window X.
- Final action (Chrome closed): 2026-12-01 01:34:19
- 10-minute wait ended; VM paused and powered off from host (no guest shutdown): 2026-12-01 01:44:21
- Acquired: UTM snapshot CG-C2-R3 (qcow2 tag 89F349B2), disk.raw SHA-256 e8c6e17a... (logs/hashes.csv), 142 s. Baseline restored 01:47:01; trial disc cleared (CD/DVD (empty)) at 01:48:13. No account cleanup needed (chat deleted in-trial).
- Export: 65 files (no IndexedDB/History, as in CG-C2-R1/R2). Scoring 597 s with .venv/bin/python. (A first scoring run with the system python3, which lacks pyahocorasick, used the slow per-pattern fallback and was stopped after ~40 min without writing output; same results either way. Run sheet and scorer updated to prevent this.)
- **Score: 6/14 strict (43%), 11/14 normalized (79%), 7 partial, 1 absent.** Prompts 1-6 complete, only in disk.raw (prompt1 also in a live Sessions file). Replies 1, 2, 4, 5, 6 complete when normalized (disk.raw); reply 3 partial under both rules (copied text includes the widget labels, as in CG-C0-R2/R3). fileA partial (marker, disk.raw). **fileB absent**: the table was uploaded and summarized (marker quoted in the reply), but after the Chrome clear its marker was found nowhere in the image.
- Cluster check (scripts/locate_hits.sh): 200 of 202 clusters with hits unallocated; the 2 allocated are prompt1 in Chrome Sessions and prompt1 in C:\Windows\System32\config\systemprofile\AppData\Local\DataSharing\Storage\DSStmp.log (Windows Data Sharing service; possibly from the clipboard paste - inference).
- disk.raw kept until the cross-check.
