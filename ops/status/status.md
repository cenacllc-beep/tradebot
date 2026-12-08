# Backup AI status

Generated 2026-12-07 22:57 La Paz (2026-12-08T02:57:30Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 98.0 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)
- tradebot-settle.yml: no run for 26.3 h (schedule allows 26.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.1 | 3.0 |
| plan10.yml | manual-only | 577.2 | - |
| plan11.yml | manual-only | 133.1 | - |
| plan15.yml | manual-only | 457.2 | - |
| plan16.yml | manual-only | 447.6 | - |
| plan17.yml | manual-only | 447.6 | - |
| plan18.yml | manual-only | 428.0 | - |
| plan19.yml | running | 1.1 | 3.0 |
| plan20.yml | manual-only | 125.8 | - |
| plan21.yml | stale | 98.0 | 30.0 |
| plan22.yml | manual-only | 127.0 | - |
| plan23.yml | running | 2.5 | 3.0 |
| plan24.yml | failed | 4.1 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 458.4 | - |
| probe19.yml | manual-only | 288.8 | - |
| probe22.yml | manual-only | 133.2 | - |
| tradebot-scan.yml | ok | 11.2 | 26.5 |
| tradebot-settle.yml | stale | 26.3 | 26.0 |
| trial-scan-backstop.yml | ok | 11.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T02:57:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-08T02:05:20Z | 0.9 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 129.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 108.0 | - |
| trial | ok | 2026-12-07T00:58:50Z | 26.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 98 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger (cron) isn’t firing — workflow may be disabled, cron syntax wrong, or GitHub’s scheduler delayed.  
**Next step:** Open the workflow file, confirm `on.schedule.cron` is correct and the workflow isn’t disabled in the Actions UI; if it looks fine, trigger a manual run to unblock.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects.  
**Next step:** Edit the workflow to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) so no `..` appears.

---

### 3. `tradebot-settle.yml` — stale (no run for 26.3 h, schedule allows 26 h)
**Likely cause:** Slight scheduler drift or a missed cron tick; the workflow is only ~0.3 h overdue.  
**Next step:** Verify the cron schedule in the file and that the workflow is enabled; if both are correct, a manual run will reset the timer — otherwise investigate scheduler health.

---

*Note: I cannot see your local PC; if any workflow relies on a self-hosted runner or local secrets, check that machine’s connectivity and runner status.*
