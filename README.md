# Comparative Forensic Analysis of Data Persistence and Deletion in Cloud-Based and Local LLMs on Windows 11

ITIS 5250, Fall 2026. Team: Janmesh Shroff, Harsh Bhatewara, Hamsita Tallapragada.

Compares recovery of deleted conversations and uploaded files from Windows 11 disk evidence: ChatGPT in Chrome vs Ollama (Llama 3.2 3B) with Open WebUI. 24 trials = 2 environments x 4 conditions (C0-C3) x 3 repetitions. Scope: the Windows endpoint only, not OpenAI servers.

## Conditions
- C0: leave chats and uploads intact
- C1: delete chats and uploaded files with the application's controls
- C2: C1, then clear Chrome history, cookies/site data and cached files (all time)
- C3: C2, then reboot Windows (do not reopen Chrome before acquisition)

## Start here
1. `docs/trial_checklist.md`: hardware needs, one-time VM setup, pilot, and the step-by-step procedure for every trial.
2. `docs/protocol.md`: decisions the team must mark Agreed before formal trials.
3. `docs/paper_draft.md`: SANS-format paper with placeholders for results.

## Layout
| Folder | Contents |
|---|---|
| `scripts/` | `make_trial_materials.py` (fixed seed, regenerates all markers); `collect_system_info.ps1` (versions for the Preparation section); `hash_evidence.ps1` (SHA-256 + evidence register, verifies working copies); `score_recovery.py` (marker search and recovery scoring, `scan` and `summarize`) |
| `trial_materials/` | Per-trial prompts and upload files, `ground_truth.csv`, `reply_log_template.csv` |
| `docs/` | Protocol, trial checklist, paper draft |
| `logs/` | `trial_log_template.csv`, `deviations.md`, and (created during trials) `reply_log.csv`, `evidence_register.csv`, `system_info_*.txt`, `screenshots/` |
| `analysis/` | Scoring sheets, recovery-rate results |
| `evidence/` | Local only; ignored by Git |

## Rules
1. **Never commit forensic images or VM disks.** Store them on the shared drive and record each SHA-256 in `logs/`.
2. **Ground truth and upload originals stay outside the test VMs.** Copy only the current trial's prompts and two files in, and stage originals outside imaged disks.
3. Analyze working copies of images, never the originals. Verify hashes after every transfer.
4. Do not commit credentials or the ChatGPT test account data.
5. Never clone or open this repo inside a test VM. It contains every trial's markers, so a copy on a VM disk would produce false recovery hits.
6. Upload the trial files exactly as checked out. `.gitattributes` keeps their bytes fixed so they match the SHA-256 values in `ground_truth.csv`; check with `Get-FileHash` before uploading.
7. One person runs each trial and a different person cross-checks the evidence (see the Trial Schedule sheet).

## Workflow
- Branch per task, short pull requests, at least one teammate reviews.
- Log every deviation from the protocol in `logs/deviations.md` with the trial ID.
