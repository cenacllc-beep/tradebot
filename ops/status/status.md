# Backup AI status

Generated 2026-12-10 03:15 La Paz (2026-12-10T07:15:03Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)
- tradebot-settle.yml: no run for 27.3 h (schedule allows 26.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.2 | 3.0 |
| plan10.yml | manual-only | 629.5 | - |
| plan11.yml | manual-only | 185.4 | - |
| plan15.yml | manual-only | 509.5 | - |
| plan16.yml | manual-only | 499.9 | - |
| plan17.yml | manual-only | 499.9 | - |
| plan18.yml | manual-only | 480.2 | - |
| plan19.yml | running | 3.2 | 3.0 |
| plan20.yml | manual-only | 178.1 | - |
| plan21.yml | ok | 12.1 | 30.0 |
| plan22.yml | manual-only | 179.3 | - |
| plan23.yml | running | 0.0 | 3.0 |
| plan24.yml | failed | 7.1 | 30.0 |
| plan26.yml | manual-only | 12.6 | - |
| plan27.yml | running | 2.0 | - |
| plan28.yml | ok | 16.7 | 28.4 |
| plan29.yml | manual-only | 12.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 510.6 | - |
| probe19.yml | manual-only | 341.1 | - |
| probe22.yml | manual-only | 185.4 | - |
| probe27.yml | manual-only | 17.6 | - |
| tradebot-scan.yml | ok | 13.2 | 26.5 |
| tradebot-settle.yml | stale | 27.3 | 26.0 |
| trial-scan-backstop.yml | ok | 13.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T07:14:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-10T07:05:24Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 182.1 | - |
| research/results | info | 2026-12-10T04:55:48Z | 2.3 | - |
| trial | ok | 2026-12-09T03:59:25Z | 27.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan24.yml` — latest run failed
**Likely cause**  
The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions now rejects relative paths with `..`. The step fails, so the job ends with a failure status even though the later git commit/push/rebase sequence succeeds.

**Suggested next step**  
Change the artifact `path` in the workflow to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside `${{ github.workspace }}`). Re-run the workflow to confirm the upload succeeds.

---

### 2. `tradebot-settle.yml` — no run for 27.3 h (schedule allows 26.0 h)
**Likely cause**  
The scheduled trigger hasn’t fired in over 27 hours. Common reasons: the workflow file was edited and not pushed to `main`, the schedule cron expression is incorrect, or GitHub Actions scheduler experienced a delay.

**Suggested next step**  
Check the workflow file on `main` to verify the `on.schedule.cron` line is present and correct. Then manually trigger a run (Actions → “Run workflow”) to confirm it executes. If it runs manually, the scheduler will resume on its next interval.

---

**Note** — I cannot see your local machine; if the `plan24.yml` path fix requires a local edit, you’ll need to push that change from your PC.
