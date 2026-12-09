# Backup AI status

Generated 2026-12-09 14:47 La Paz (2026-12-09T18:47:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- live20.yml: no run for 6.1 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 6.1 | 3.0 |
| plan10.yml | manual-only | 617.0 | - |
| plan11.yml | manual-only | 172.9 | - |
| plan15.yml | manual-only | 497.1 | - |
| plan16.yml | manual-only | 487.5 | - |
| plan17.yml | manual-only | 487.5 | - |
| plan18.yml | manual-only | 467.8 | - |
| plan19.yml | ok | 6.1 | 3.0 |
| plan20.yml | manual-only | 165.7 | - |
| plan21.yml | ok | 25.9 | 30.0 |
| plan22.yml | manual-only | 166.8 | - |
| plan23.yml | running | 4.0 | 3.0 |
| plan24.yml | failed | 21.4 | 30.0 |
| plan26.yml | manual-only | 0.2 | - |
| plan27.yml | running | 0.2 | - |
| plan28.yml | ok | 4.2 | 28.4 |
| plan29.yml | manual-only | 0.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 498.2 | - |
| probe19.yml | manual-only | 328.7 | - |
| probe22.yml | manual-only | 173.0 | - |
| probe27.yml | manual-only | 5.1 | - |
| tradebot-scan.yml | ok | 0.7 | 26.5 |
| tradebot-settle.yml | ok | 14.8 | 26.0 |
| trial-scan-backstop.yml | ok | 1.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T18:47:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-09T18:05:23Z | 0.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 169.7 | - |
| research/results | info | 2026-12-09T18:39:07Z | 0.1 | - |
| trial | ok | 2026-12-09T03:59:25Z | 14.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 6.1 h, schedule expects ≤ 3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: GitHub Actions scheduler delay, workflow disabled/paused in the UI, or no available runners at the scheduled times.

**Suggested next step**  
Open the workflow in the Actions tab → check “Run workflow” button is enabled and the cron schedule is correct. If it looks fine, manually trigger one run to verify the pipeline works; the next scheduled run should resume automatically.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The path uses `..`, which GitHub Actions rejects. The subsequent git commit/push steps run and eventually succeed (after a rebase), but the job fails because the artifact upload step errored.

**Suggested next step**  
Edit the workflow file (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path or a path relative to the repository root (e.g., `../plan24_store` → `plan24_store` after adjusting `working-directory`, or use `${{ github.workspace }}/../plan24_store`). Re-run the workflow to confirm the upload succeeds.

---

**Note**: Your local PC isn’t visible from here; if either workflow relies on self-hosted runners on your machine, check that the runner service is running and online.
