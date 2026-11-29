<!--
WORKING DRAFT. Everything in [square brackets] must be replaced with real values from the trials.
Do not fill any result, number, screenshot, or hash that the team did not actually observe.

Before submitting, check against the grading rubric:
  - SANS format: Overview, Preparation, Analysis, Conclusion (keep these section names).
  - Never say a person did something or that anything is "proved". Write "the test user account",
    "the application", "the system". Search the final text for: prove, proved, proof, he, she, guilty.
  - Every Analysis question is restated right above its answer.
  - Explanations must make sense to someone with no technical background.
  - Every screenshot is cropped/highlighted on the relevant part and has a numbered caption.
  - Every tool has a version number. The image hash verification is described.
  - At most one spelling/grammar/formatting issue per section.
-->

# Comparative Forensic Analysis of Data Persistence and Deletion in Cloud-Based and Local Large Language Models on Windows 11

ITIS 5250 – Digital Forensics | Fall 2026 | Original Research
The University of North Carolina at Charlotte

Janmesh Shroff (801349286), Harsh Bhatewara (801410002), Hamsita Tallapragada (801352244)

---

## 1 Overview

### 1.1 Background

AI chatbots are now part of everyday computer use. People type questions into them and upload documents for the chatbot to read. When an investigation involves a computer that was used with a chatbot, an examiner needs to know whether those conversations and documents can still be found on the computer after the chats were deleted.

Two kinds of chatbot were compared. The first is ChatGPT, which runs on OpenAI's servers and is used through the Google Chrome web browser. The second is Llama 3.2 (3 billion parameters), an AI model that runs entirely on the computer itself through a program called Ollama, with a chat page provided by Open WebUI and also opened in Chrome. Because the second chatbot keeps its data on the computer, it might leave more data behind after deletion. Because the first one keeps its data on remote servers, the computer might hold less. Nobody had compared the two under the same deletion steps on Windows 11, which is the gap this project addresses.

This study looked only at what remains on the Windows computer. It did not examine, and cannot draw conclusions about, data held on OpenAI's servers.

### 1.2 Request

This examination was requested by [Professor name], instructor of ITIS 5250 – Digital Forensics at UNC Charlotte, as the graduate original-research project for Fall 2026. The team proposed the topic on [proposal date] and the instructor approved it on [approval date].

The request was to carry out original laboratory research using the scientific method and to answer the following questions:

1. Can conversations be recovered from the computer after they are deleted in the chatbot application?
2. Can the exact prompts typed into the chatbot, and the exact replies it produced, be recovered?
3. Can uploaded documents be recovered after they are deleted?
4. Where on the computer are the recoverable traces stored?
5. Does clearing Chrome's browsing data remove the recoverable conversation evidence?
6. Does restarting Windows change what can be recovered?
7. Which environment, ChatGPT in Chrome or Ollama with Open WebUI, leaves more recoverable conversation data after deletion and browser-data clearing?
8. Which forensic tools were effective at recovering this information?

Question 7 was tested as a formal hypothesis:

- **Hypothesis (H1):** the local Ollama and Open WebUI environment will have a higher complete-message recovery rate than ChatGPT in Chrome after deletion and browser-data clearing.
- **Null hypothesis (H0):** the local environment will not have a higher complete-message recovery rate under the same conditions.

### 1.3 Key terms in plain language

| Term | Meaning |
|---|---|
| Virtual machine (VM) | A complete computer simulated inside another computer, so it can be reset to an identical starting point before every test. |
| Snapshot | A saved copy of a virtual machine's state that the machine can be reset to. |
| Forensic image | An exact copy of a disk drive, including deleted areas, made so that the original is never changed during examination. |
| SHA-256 hash | A 64-character "fingerprint" calculated from a file. If even one character of the file changes, the fingerprint changes. Matching fingerprints show a copy is identical to the original. |
| Marker | A unique code (for example `PRM-39CE1F6217`) placed inside every test message and file, so that any copy found on the disk can be matched to exactly one test item. |
| Browser cache | Copies of web content that Chrome saves on the disk to load pages faster. |
| Database / WAL file | Open WebUI stores chats in a database file (`webui.db`). Recent changes are first written to a companion "write-ahead log" (`webui.db-wal`), which can hold older copies of records. |
| Pagefile | A Windows file (`pagefile.sys`) where the system temporarily moves memory contents to disk. It can hold fragments of whatever was in memory. |
| Unallocated space | Parts of the disk that Windows considers free. Deleted data often stays there until something new overwrites it. |

---

## 2 Preparation

### 2.1 Examination environment

| Component | Details |
|---|---|
| Host computer | [model], [CPU], [RAM] GB RAM, Windows [edition] [version/build] |
| Evidence storage | [external drive model and capacity], NTFS |
| Virtualization | Oracle VirtualBox [version] |
| Test VM: ChatGPT (CG) | Windows 11 [edition] [build], [n] vCPU, [n] GB RAM, 60 GB dynamic disk, local account `labuser` |
| Test VM: Ollama (OL) | Windows 11 [edition] [build], [n] vCPU, [n] GB RAM, 60 GB dynamic disk, local account `labuser` |
| Browser (both VMs) | Google Chrome [version] |
| Cloud chatbot | ChatGPT web, model [name as shown], dedicated study account, settings: [memory on/off, history on/off] |
| Local chatbot | Ollama [version], model `llama3.2:3b` (digest [digest]), Open WebUI [version] ([native/Docker]), data folder `C:\LLMLab\OpenWebUIData` |

System details were collected with `scripts/collect_system_info.ps1`; the full outputs are in Appendix A.

### 2.2 Tools

| Tool | Version | Purpose |
|---|---|---|
| FTK Imager | [version] | Opening and exporting files from disk images |
| Autopsy | [version] | Keyword searches and deleted-file analysis of disk images |
| DB Browser for SQLite | [version] | Viewing Open WebUI database and WAL contents |
| VirtualBox (VBoxManage) | [version] | Snapshot restore, pausing, memory capture, disk export |
| Python | [version] | `score_recovery.py`: marker search and recovery scoring |
| PowerShell | [version] | `hash_evidence.ps1`: SHA-256 hashing and evidence register; system documentation |
| Volatility 3 | [version, or "not used"] | Supplemental memory analysis |
| Microsoft Excel | [version] | Results tables and charts |

### 2.3 Test data

Each trial used six standard prompts (for example, "List four common causes of slow Wi-Fi") and two small fictional upload files: a text memo and a CSV table. Every prompt ended by asking the chatbot to finish its reply with a unique code word, and every file contained its own unique code. These codes are the markers used to find and match evidence. All data was fictional. The prompts, file fingerprints, and the chatbot's actual replies were recorded on the host computer, outside the test machines, as the ground truth for scoring. The upload files were read from a shared folder on the host, so their originals were never written to the test machines' disks.

### 2.4 Experimental design

Two environments were each tested under four conditions, three times each, for 24 trials:

| Condition | What the test user account did before acquisition |
|---|---|
| C0 – Normal use (control) | Nothing deleted; Chrome left open |
| C1 – Application deletion | Deleted the conversation and uploaded files with the application's own controls |
| C2 – Browser clearing | C1, then cleared Chrome history, download history, cookies and site data, and cached files for all time |
| C3 – Restart | C2, then restarted Windows without reopening Chrome |

Every trial started from the same clean snapshot. After the final action the team waited [5] minutes, paused the virtual machine, powered it off without a Windows shutdown (so nothing new was written), and exported the disk as a single image. [State the number of trials actually completed per cell, and any changes, from `logs/deviations.md`.]

### 2.5 Evidence acceptance and hash verification

For each trial, the exported disk image [and memory capture] was hashed with SHA-256 immediately after export, and the value was written to the evidence register (`logs/evidence_register.csv`, Appendix B) with the trial ID, time, and operator. A working copy was then made and hashed again; analysis started only when the two fingerprints matched. [State how many images were verified; report any mismatch and what was done.] Original images were kept unchanged on [storage], and all examination was performed on working copies. Example: the image for trial [ID] had SHA-256 `[hash]` both at acquisition and on the working copy.

---

## 3 Analysis

**How the evidence was scored.** For each trial, the team searched the whole disk image (which includes deleted areas) and exported files (which show where on the disk the data sits) for that trial's markers. Each of the 14 test items was then scored:

- **Complete** – the full prompt or reply text, exactly as recorded, was found; for a file, its exact contents were found (same SHA-256 fingerprint).
- **Partial** – the marker was found with part of the item, but not all of it.
- **Absent** – the marker was not found anywhere.

Finding the same item more than once did not increase its score. The main measure is the **complete-message recovery rate**: complete prompts and replies divided by 12. Files are reported separately as complete files divided by 2.

### Results overview

Table 1. Complete-message recovery rate by environment and condition (mean of [n] trials, range in brackets). Source: `analysis/summary_by_cell.csv`.

| Condition | ChatGPT in Chrome | Ollama + Open WebUI |
|---|---|---|
| C0 – Normal use | [ ]% ([ ]–[ ]) | [ ]% ([ ]–[ ]) |
| C1 – App deletion | [ ]% ([ ]–[ ]) | [ ]% ([ ]–[ ]) |
| C2 – Browser clearing | [ ]% ([ ]–[ ]) | [ ]% ([ ]–[ ]) |
| C3 – Restart | [ ]% ([ ]–[ ]) | [ ]% ([ ]–[ ]) |

Table 2. Complete uploaded-file recovery rate, same layout. [Fill from `file_rate_pct`.]

Figure [1]. [Bar chart of Table 1, one bar per environment for each condition, with each trial shown as a dot.]

Every trial's individual result is listed in Appendix C (`analysis/summary_by_trial.csv`).

---

### Question 1: Can conversations be recovered from the computer after they are deleted in the chatbot application?

**Answer:** [Yes/No/Partly, for each environment, with the C1 numbers.]

**Explanation:** [In plain words: after the test user account deleted the conversation in ChatGPT, [x] of 12 messages were still found complete on the disk on average; in Open WebUI, [y] of 12. Say what "found" means: the full text was still stored in [location], even though the application no longer showed the conversation.]

**Why it matters:** [Deleting a chat in the application does / does not remove it from the computer, so an examiner should / need not search for it.]

Figure [n]. [Screenshot, cropped and highlighted on the recovered text and its marker, with caption naming the trial, tool, and location.]

### Question 2: Can the exact prompts typed into the chatbot, and the exact replies it produced, be recovered?

**Answer:** [Prompts: …; replies: …, per environment and condition.]

**Explanation:** [Compare prompt recovery with reply recovery. If one was found more often, explain where each was stored in plain terms.]

**Why it matters:** [ ]

### Question 3: Can uploaded documents be recovered after they are deleted?

**Answer:** [Per environment and condition, from Table 2.]

**Explanation:** [Was the exact file found (same fingerprint as the original), or only its text, for example inside a database record? Explain the difference in plain words: an exact copy shows the document itself was kept; extracted text shows the application kept what it read from it.]

**Why it matters:** [ ]

### Question 4: Where on the computer are the recoverable traces stored?

**Answer:** [List of locations where items were found, e.g. Chrome Cache, IndexedDB, Local Storage, `webui.db`, `webui.db-wal`, `uploads\`, `pagefile.sys`, unallocated space.]

Table 3. Locations where complete or partial items were found. [Rows: location; columns: CG and OL; cells: number of trials with at least one item found there.]

**Explanation:** [For each location, one sentence on what it is and why the data was there, written for a non-technical reader.]

### Question 5: Does clearing Chrome's browsing data remove the recoverable conversation evidence?

**Answer:** [Compare C1 with C2 for each environment.]

**Explanation:** [Chrome's clearing tool removes the browser's own stored copies. Explain whether that affected each environment, and why Open WebUI's own database is or is not affected by clearing Chrome.]

### Question 6: Does restarting Windows change what can be recovered?

**Answer:** [Compare C2 with C3.]

**Explanation:** [Explain whether anything was lost or remained after a restart, e.g. pagefile contents or database changes being merged when the program closed.]

### Question 7: Which environment leaves more recoverable conversation data after deletion and browser-data clearing?

**Answer:** [Compare the C2 complete-message rates: ChatGPT [ ]% vs Ollama/Open WebUI [ ]%, a difference of [ ] percentage points. State whether this matches the hypothesis.]

**Explanation:** [The result is consistent / not consistent with H1. With three trials per condition (or fewer, if fewer were completed), this is an exploratory comparison: it describes what was observed in these trials and does not establish a statistically significant difference. Report every trial, not only the average.]

### Question 8: Which forensic tools were effective at recovering this information?

**Answer:** [Which tool found what.]

Table 4. Tool effectiveness. [Rows: tool; columns: what it found, what it missed, time taken.]

**Explanation:** [e.g. a whole-disk marker search found items in deleted space that a file-by-file view could not; DB Browser showed rows in the WAL file; some Chrome storage is compressed and was not readable by a plain text search.]

---

## 4 Conclusion

### 4.1 Summary

[Professor name] requested an original comparison of how much deleted chatbot data remains on a Windows 11 computer when the chatbot runs in the cloud (ChatGPT in Chrome) versus locally (Ollama with Open WebUI). The team ran [24] controlled trials across four deletion conditions and examined forensic images of each test machine.

[One short paragraph per question, in the same order as the Analysis, stating the answer in one or two sentences.]

[State whether the observations are consistent with H1 or with H0, as an observation from these trials only.]

### 4.2 Limitations

- **Small sample.** Three trials per environment and condition [or the number actually completed] allow a description of what was observed, not statistically significant conclusions.
- **Endpoint only.** Data held on OpenAI's servers was not examined; finding nothing on the computer says nothing about the servers.
- **Compressed and encoded storage.** Some Chrome storage (Cache and IndexedDB) is compressed, so a plain search can miss data that is present. [State whether this was addressed.]
- **Software versions.** ChatGPT is updated by OpenAI without notice; results apply to the versions recorded in Section 2.
- **Virtual machines.** The test machines were virtual. Physical computers with solid-state drives may erase deleted data sooner because of TRIM.
- **Copy-and-paste.** Prompts were pasted through the shared clipboard and replies copied with the application's copy button, the same way in both environments. [Note any effect.]
- [Each deviation from `logs/deviations.md`.]

### 4.3 Future work

[e.g. more repetitions, the ChatGPT Windows desktop app, other local tools such as LM Studio, timing studies of when deleted data is overwritten.]

---

## Works Cited

<!-- Check every entry before submitting. The two proposal drafts cite different Murtuza papers;
     keep the one the literature review actually used. Add references for any technique not covered in class. -->

Joun, Jihun. "Forensic Analysis from Generative AI Web Application Memory: A ChatGPT Case Study." *Forensic Science International: Digital Investigation*, vol. 58, Sept. 2026, article 302175, https://doi.org/10.1016/j.fsidi.2026.302175. Accessed 7 Oct. 2026.

Kankanamge, Malithi Wanniarachchi, et al. "Digital Forensic Investigation of the ChatGPT Windows Application." *arXiv*, 29 May 2025, arXiv:2505.23938, https://doi.org/10.48550/arXiv.2505.23938. Preprint. Accessed 7 Oct. 2026.

Kent, Karen, et al. *Guide to Integrating Forensic Techniques into Incident Response*. National Institute of Standards and Technology, Aug. 2006. NIST Special Publication 800-86, https://doi.org/10.6028/NIST.SP.800-86. Accessed 7 Oct. 2026.

Murtuza, Shariq. "Forensic Implications of Localized AI: Artifact Analysis of Ollama, LM Studio, and llama.cpp." *arXiv*, 25 Mar. 2026, arXiv:2603.23996, https://doi.org/10.48550/arXiv.2603.23996. Preprint. Accessed 7 Oct. 2026.

Ollama. "llama3.2." *Ollama Model Library*, https://ollama.com/library/llama3.2. Accessed 7 Oct. 2026.

Ollama. "Windows." *Ollama Documentation*, https://docs.ollama.com/windows. Accessed 7 Oct. 2026.

OpenAI. "Chat and File Retention in ChatGPT." *OpenAI Help Center*, https://help.openai.com/en/articles/8983778-chat-and-file-retention-in-chatgpt. Accessed 7 Oct. 2026.

Open WebUI. "Backups." *Open WebUI Documentation*, https://docs.openwebui.com/tutorials/maintenance/backups/. Accessed 7 Oct. 2026.

Open WebUI. "Exporting & Importing DB." *Open WebUI Documentation*, https://docs.openwebui.com/tutorials/maintenance/database/. Accessed 7 Oct. 2026.

---

## Appendices

- **A.** System information outputs (`logs/system_info_*.txt`)
- **B.** Evidence register with SHA-256 values (`logs/evidence_register.csv`)
- **C.** Per-trial results (`analysis/summary_by_trial.csv`)
- **D.** Trial log (`logs/trial_log.csv`) and deviations (`logs/deviations.md`)
- **E.** Ground truth (`trial_materials/ground_truth.csv`) and reply log (`logs/reply_log.csv`)
- **F.** Scripts (`scripts/`)
