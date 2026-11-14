# Protocol (working draft, agree by Nov 16)

**Question:** After deletion and browser-data clearing, how much conversation and uploaded-file content is recoverable from Windows 11 disk evidence, and does recovery differ between ChatGPT in Chrome and Ollama + Open WebUI?

**H1:** local environment has a higher recovery rate. **H0:** it does not.

**Primary measure:** % of 14 items (6 prompts + 6 replies + 2 uploaded files) recovered completely. Partial recovery, evidence paths and timestamps recorded separately.

**Analysis:** 3 repetitions per cell; report every trial and the range; descriptive conclusions only.

## Decisions (mark Agreed when settled)
| Decision | Choice | Status |
|---|---|---|
| C2 clearing | Chrome History, Cookies and site data, Cached images and files; All time; same in both VMs | To agree |
| Fixed delay after final action | one value (e.g. 10 min), never changed | To agree |
| Acquisition | pause VM (no guest shutdown); copy all virtual disk files; FTK Imager; SHA-256; verify before analysis | To agree |
| Local stack | native vs Docker/WSL, decided in pilot (extra virtual disk if Docker/WSL) | To agree |
| ChatGPT account | dedicated test account, identical settings every trial | To agree |
| Extra sources | include pagefile.sys and hiberfil.sys; memory capture supplemental, reported separately | To agree |
| Ground truth | stored outside VMs; upload originals staged outside imaged disks | To agree |

## Per-trial procedure
1. Restore the baseline snapshot; open a fresh conversation.
2. Enter the six prompts from `trial_materials/<trial>/prompts.txt`; paste each reply verbatim into the reply log with a timestamp.
3. Upload the two files for that trial.
4. Apply the assigned condition (C0-C3); record exact actions.
5. Wait the fixed delay, pause the VM, image all virtual disks, record SHA-256.
6. Analyze working copies (Autopsy, SQLite tools, marker searches); score each item complete / partial / absent against ground truth.

## Timeline (due Dec 2)
Nov 14-16 protocol + VM build; Nov 17-19 pilot (go/no-go Nov 19); Nov 20-25 trials; Nov 26-29 analysis; Nov 30-Dec 1 writing; Dec 2 submit.
