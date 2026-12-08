# Backup AI status

Generated 2026-12-08 02:27 La Paz (2026-12-08T06:27:40Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 101.5 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.6 | 3.0 |
| plan10.yml | manual-only | 580.7 | - |
| plan11.yml | manual-only | 136.6 | - |
| plan15.yml | manual-only | 460.7 | - |
| plan16.yml | manual-only | 451.1 | - |
| plan17.yml | manual-only | 451.1 | - |
| plan18.yml | manual-only | 431.5 | - |
| plan19.yml | running | 4.6 | 3.0 |
| plan20.yml | manual-only | 129.3 | - |
| plan21.yml | stale | 101.5 | 30.0 |
| plan22.yml | manual-only | 130.5 | - |
| plan23.yml | running | 0.5 | 3.0 |
| plan24.yml | failed | 7.6 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 461.9 | - |
| probe19.yml | manual-only | 292.3 | - |
| probe22.yml | manual-only | 136.7 | - |
| tradebot-scan.yml | ok | 14.7 | 26.5 |
| tradebot-settle.yml | ok | 0.2 | 26.0 |
| trial-scan-backstop.yml | ok | 0.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T06:27:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-08T06:25:20Z | 0.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 133.3 | - |
| research/results | info | 2026-12-03T14:59:39Z | 111.5 | - |
| trial | ok | 2026-12-08T06:15:58Z | 0.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 101.5 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) either isn’t firing or the workflow was disabled/edited. GitHub Actions can skip scheduled runs if the repo has no recent activity, if the cron syntax is invalid, or if the workflow file was moved/renamed.

**Next step**  
Open the workflow file in the repo (`.github/workflows/plan21.yml`) and verify:  
- `on.schedule.cron` is valid and not commented out.  
- The workflow isn’t disabled in the UI (Actions → plan21 → “Disable workflow” not clicked).  
- The repo has had at least one push in the last 60 days (GitHub pauses cron on completely inactive repos).  
If all looks correct, manually trigger a run (Actions → plan21 → “Run workflow”) to un-stick it.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
The `actions/upload-artifact` step received a path containing `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions rejects relative pathing (`..` or `.`) in the `path` input. The step fails, which marks the job failed even though the later git commit/push steps succeeded.

**Next step**  
Edit the workflow (`.github/workflows/plan24.yml`) and change the `path` for `actions/upload-artifact` to an absolute path without `..`, e.g.:
```yaml
path: /home/runner/work/tradebot/plan24_store
```
or use `${{ github.workspace }}/../plan24_store` (but note `${{ github.workspace }}` is `/home/runner/work/tradebot/tradebot`, so you’d still need `..`). Simplest: write the store inside the workspace (e.g. `plan24_store`) and upload `plan24_store`.

---

**Note** — I cannot see your local PC. If `plan21.yml`’s cron depends on a local runner or a machine that was offline, that would also explain the gap.
