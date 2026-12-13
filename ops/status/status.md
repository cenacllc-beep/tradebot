# Backup AI status

Generated 2026-12-13 05:15 La Paz (2026-12-13T09:15:50Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 6.4 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.2 | 3.0 |
| plan10.yml | manual-only | 703.5 | - |
| plan11.yml | manual-only | 259.4 | - |
| plan15.yml | manual-only | 583.5 | - |
| plan16.yml | manual-only | 574.0 | - |
| plan17.yml | manual-only | 573.9 | - |
| plan18.yml | manual-only | 554.3 | - |
| plan19.yml | running | 0.2 | 3.0 |
| plan20.yml | manual-only | 252.2 | - |
| plan21.yml | ok | 12.3 | 30.0 |
| plan22.yml | manual-only | 253.3 | - |
| plan23.yml | stale | 6.4 | 3.0 |
| plan24.yml | failed | 8.1 | 30.0 |
| plan26.yml | manual-only | 86.7 | - |
| plan27.yml | running | 0.7 | - |
| plan28.yml | ok | 18.3 | 28.4 |
| plan29.yml | manual-only | 86.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 584.7 | - |
| probe19.yml | manual-only | 415.1 | - |
| probe22.yml | manual-only | 259.5 | - |
| probe27.yml | manual-only | 91.6 | - |
| tradebot-scan.yml | ok | 13.4 | 26.5 |
| tradebot-settle.yml | ok | 1.5 | 26.0 |
| trial-scan-backstop.yml | ok | 1.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T09:15:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-13T09:06:37Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 256.1 | - |
| research/results | info | 2026-12-13T07:51:00Z | 1.4 | - |
| trial | ok | 2026-12-13T07:44:12Z | 1.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-13 09:15 UTC**

---

### 1. `plan23.yml` — **stale** (no run for 6.4 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has a syntax error or invalid cron expression.  
- Repository settings disable Actions or scheduled workflows.  
- Concurrency/group limits blocked the run.  
- Runner queue was full at the scheduled times.

**Suggested next step**  
Open the workflow file in the Actions tab, click “Run workflow” manually once. If it runs, check the cron syntax and repository Actions permissions. If it still doesn’t run, inspect the repository’s Actions settings (Settings → Actions → General) for “Allow scheduled workflows.”

---

### 2. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
**Likely cause**  
The job failed at the **artifact upload** step:  
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
GitHub Actions’ `upload-artifact` action rejects paths containing `..`. The workflow then attempted a commit/push, which initially failed due to a race (remote had new commits), but the rebase+retry succeeded. The artifact upload failure is what marked the run red.

**Suggested next step**  
Edit `plan24.yml` and change the `path` input for `actions/upload-artifact` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved via `realpath`). Do **not** use `..` in the pattern. Re-run the workflow to confirm the upload succeeds.

---

**Note**: I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also cause failures, but the logs above point to the two issues described.
