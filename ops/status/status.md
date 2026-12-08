# Backup AI status

Generated 2026-12-08 05:55 La Paz (2026-12-08T09:55:19Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 105.0 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.0 | 3.0 |
| plan10.yml | manual-only | 584.1 | - |
| plan11.yml | manual-only | 140.1 | - |
| plan15.yml | manual-only | 464.2 | - |
| plan16.yml | manual-only | 454.6 | - |
| plan17.yml | manual-only | 454.6 | - |
| plan18.yml | manual-only | 434.9 | - |
| plan19.yml | ok | 8.1 | 3.0 |
| plan20.yml | manual-only | 132.8 | - |
| plan21.yml | stale | 105.0 | 30.0 |
| plan22.yml | manual-only | 133.9 | - |
| plan23.yml | running | 2.2 | 3.0 |
| plan24.yml | failed | 11.0 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 465.3 | - |
| probe19.yml | manual-only | 295.8 | - |
| probe22.yml | manual-only | 140.1 | - |
| tradebot-scan.yml | ok | 18.1 | 26.5 |
| tradebot-settle.yml | ok | 3.6 | 26.0 |
| trial-scan-backstop.yml | ok | 3.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T09:54:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-08T07:05:19Z | 2.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 136.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 114.9 | - |
| trial | ok | 2026-12-08T06:15:58Z | 3.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — *stale* (no run for 105 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) isn’t firing. Common reasons:  
- Cron syntax error in the workflow file.  
- Workflow was disabled manually or via API.  
- Repository settings block scheduled workflows (e.g., “Allow GitHub Actions” unchecked, or fork policy).  
- GitHub’s scheduler delayed/skipped runs (rare but possible).

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule.cron` expression. Then check the Actions tab → “Workflow runs” → “plan21.yml” → “Run workflow” button: if it’s missing, the workflow is disabled or the repo settings block schedules. Re-enable or fix the cron, then trigger a manual run to confirm.

---

### 2. `plan24.yml` — *failed* (latest run error)

**Likely cause**  
The `actions/upload-artifact` step failed with:  
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push steps ran and eventually succeeded (after a rebase), but the job failed because the upload step errored.

**Suggested next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input for `actions/upload-artifact` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or a path inside `$GITHUB_WORKSPACE`). Re-run the workflow.

---

**Note** — I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also cause failures, but the logs above point to the two issues described.
