# Backup AI status

Generated 2026-12-06 07:40 La Paz (2026-12-06T11:40:37Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 58.7 h (schedule allows 30.0 h)
- plan23.yml: no run for 4.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.4 | 3.0 |
| plan10.yml | manual-only | 537.9 | - |
| plan11.yml | manual-only | 93.8 | - |
| plan15.yml | manual-only | 417.9 | - |
| plan16.yml | manual-only | 408.4 | - |
| plan17.yml | manual-only | 408.4 | - |
| plan18.yml | manual-only | 388.7 | - |
| plan19.yml | running | 1.4 | 3.0 |
| plan20.yml | manual-only | 86.5 | - |
| plan21.yml | stale | 58.7 | 30.0 |
| plan22.yml | manual-only | 87.7 | - |
| plan23.yml | stale | 4.2 | 3.0 |
| plan24.yml | failed | 17.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 419.1 | - |
| probe19.yml | manual-only | 249.6 | - |
| probe22.yml | manual-only | 93.9 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 11.1 | 26.0 |
| trial-scan-backstop.yml | ok | 2.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T11:40:12Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T11:25:19Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 90.6 | - |
| research/results | info | 2026-12-03T14:59:39Z | 68.7 | - |
| trial | ok | 2026-12-06T00:58:45Z | 10.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Issues**

---

### 1. `plan21.yml` — Stale (no run for 58.7 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire — common reasons are a mis‑written cron, the workflow file being disabled, or GitHub’s scheduler backlog.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan23.yml` — Stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, cron error, or workflow disabled.  
**Next step:** Check the cron syntax in `plan23.yml` and run it manually once to prove it works.

---

### 3. `plan24.yml` — Failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects paths containing `..`. The job failed at artifact upload, even though the later git commit/push succeeded after a rebase.  
**Next step:** Edit the workflow to use an absolute or workspace‑relative path without `..` (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace), then re‑run.

---

**Note:** All three issues are on the GitHub Actions side; nothing indicates a problem on your local PC.
