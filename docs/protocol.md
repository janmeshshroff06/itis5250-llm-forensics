# Protocol (working draft, agree by Nov 16)

**Question:** After deletion and browser-data clearing, how much conversation and uploaded-file content is recoverable from Windows 11 disk evidence, and does recovery differ between ChatGPT in Chrome and Ollama + Open WebUI?

**H1:** local environment has a higher recovery rate. **H0:** it does not.

**Primary measure:** % of 14 items (6 prompts + 6 replies + 2 uploaded files) recovered completely. Partial recovery, evidence paths and timestamps recorded separately.

**Analysis:** 3 repetitions per cell; report every trial and the range; descriptive conclusions only.

## Decisions (mark Agreed when settled)
| Decision | Choice | Status |
|---|---|---|
| C2 clearing | Chrome History, Cookies and site data, Cached images and files; All time; same in both VMs | To agree |
| Fixed delay after final action | one value (e.g. 10 min), never changed. Note: the proposal text says 5 min; pick one and update both | To agree |
| Acquisition | pause VM (no guest shutdown); copy all virtual disk files; FTK Imager; SHA-256; verify before analysis | To agree |
| Local stack | native vs Docker/WSL, decided in pilot (extra virtual disk if Docker/WSL) | To agree |
| ChatGPT account | dedicated test account, identical settings every trial | To agree |
| Extra sources | include pagefile.sys and hiberfil.sys; memory capture supplemental, reported separately | To agree |
| Ground truth | stored outside VMs; upload originals staged outside imaged disks | To agree |

## Per-trial procedure
1. Restore the baseline snapshot; open a fresh conversation.
2. Enter the six prompts from `trial_materials/<trial>/prompts.txt`; paste each reply verbatim into the reply log with a timestamp.
3. Upload the two files for that trial.
4. Apply the assigned condition (C0-C2; C3 dropped); record exact actions.
5. Wait the fixed delay, pause the VM, image all virtual disks, record SHA-256.
6. Analyze working copies (Autopsy, SQLite tools, marker searches); score each item complete / partial / absent against ground truth.

## Scoring notes
- Two scores per item: strict (exact bytes) and normalized (prompt/reply text with Markdown removed and whitespace collapsed, for apps that store a plain-text copy, e.g. ChatGPT IndexedDB). Files: exact bytes only. See score_evidence.py.
- Each prompt asks the model to end its reply with the prompt's own marker, so a `PRM-...` hit alone cannot tell a prompt from its reply. Score a prompt by its full prompt text and a reply by its verbatim text from the reply log; a marker hit only locates candidates.
- In the pilot, check that Llama 3.2 3B and ChatGPT actually end each reply with the marker. If a reply omits it, record that in the reply log (`reply_contains_marker`) and score that reply by text alone.
- An uploaded file counts as recovered only if the recovered bytes match its SHA-256 in `ground_truth.csv`; marker-only hits count as partial.

## Timeline (due Dec 2)
Nov 14-16 protocol + VM build; Nov 17-19 pilot (go/no-go Nov 19); Nov 20-25 trials; Nov 26-29 analysis; Nov 30-Dec 1 writing; Dec 2 submit.
