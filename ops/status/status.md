# Backup AI status

Generated 2026-12-13 09:48 La Paz (2026-12-13T13:48:28Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.7 | 3.0 |
| plan10.yml | manual-only | 708.0 | - |
| plan11.yml | manual-only | 263.9 | - |
| plan15.yml | manual-only | 588.1 | - |
| plan16.yml | manual-only | 578.5 | - |
| plan17.yml | manual-only | 578.5 | - |
| plan18.yml | manual-only | 558.8 | - |
| plan19.yml | running | 4.7 | 3.0 |
| plan20.yml | manual-only | 256.7 | - |
| plan21.yml | ok | 16.9 | 30.0 |
| plan22.yml | manual-only | 257.8 | - |
| plan23.yml | running | 2.0 | 3.0 |
| plan24.yml | failed | 12.6 | 30.0 |
| plan26.yml | manual-only | 91.2 | - |
| plan27.yml | running | 0.2 | - |
| plan28.yml | ok | 0.2 | 28.4 |
| plan29.yml | manual-only | 91.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 589.2 | - |
| probe19.yml | manual-only | 419.7 | - |
| probe22.yml | manual-only | 264.0 | - |
| probe27.yml | manual-only | 96.1 | - |
| tradebot-scan.yml | ok | 17.9 | 26.5 |
| tradebot-settle.yml | ok | 6.1 | 26.0 |
| trial-scan-backstop.yml | ok | 6.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T13:42:19Z | 0.1 | 6 |
| research/data/plan19 | ok | 2026-12-13T13:25:21Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 260.7 | - |
| research/results | info | 2026-12-13T12:54:42Z | 0.9 | - |
| trial | ok | 2026-12-13T07:44:12Z | 6.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml — failed**

**Likely cause**  
The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids relative pathing with `.` or `..`, so the upload failed and the job stopped there.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either—use a path fully inside the workspace or set `PLAN24_STORE` to a workspace-relative directory like `plan24_store` and reference it as `plan24_store`).

---

**Secondary observation (not a blocker)**  
The log shows `download finished; still to fetch: {"market_days": 80, "metar_files": 68}`. This means the data fetch didn’t complete in this run; the workflow is designed to retry later. No action needed unless the backlog keeps growing.

---

**Note**  
The git push initially failed due to a concurrent commit on `main`, but the built-in rebase/retry logic succeeded on the second attempt. That part is working as intended.
