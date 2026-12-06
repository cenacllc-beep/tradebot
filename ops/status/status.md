# Backup AI status

Generated 2026-12-06 11:10 La Paz (2026-12-06T15:10:41Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 62.2 h (schedule allows 30.0 h)
- plan23.yml: no run for 7.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.9 | 3.0 |
| plan10.yml | manual-only | 541.4 | - |
| plan11.yml | manual-only | 97.3 | - |
| plan15.yml | manual-only | 421.4 | - |
| plan16.yml | manual-only | 411.9 | - |
| plan17.yml | manual-only | 411.9 | - |
| plan18.yml | manual-only | 392.2 | - |
| plan19.yml | running | 4.9 | 3.0 |
| plan20.yml | manual-only | 90.0 | - |
| plan21.yml | stale | 62.2 | 30.0 |
| plan22.yml | manual-only | 91.2 | - |
| plan23.yml | stale | 7.7 | 3.0 |
| plan24.yml | failed | 21.2 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 422.6 | - |
| probe19.yml | manual-only | 253.1 | - |
| probe22.yml | manual-only | 97.4 | - |
| tradebot-scan.yml | ok | 1.4 | 26.5 |
| tradebot-settle.yml | ok | 14.6 | 26.0 |
| trial-scan-backstop.yml | ok | 1.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T15:10:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T15:05:20Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 94.1 | - |
| research/results | info | 2026-12-03T14:59:39Z | 72.2 | - |
| trial | ok | 2026-12-06T00:58:45Z | 14.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-06**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The job then proceeds to commit/push, but the workflow is marked failed because the artifact upload step errored.

**Next step:** In the workflow file, change the artifact `path` to an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path via `realpath`).

---

### plan21.yml — **Stale (62.2 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: workflow file syntax error, schedule cron mis‑configured, GitHub Actions service delay, or the workflow was disabled/renamed.

**Next step:** Open the workflow file and verify the `on.schedule.cron` expression is valid and the file is in `.github/workflows/`. Then manually trigger a run (Actions → plan21.yml → “Run workflow”) to confirm it executes.

---

### plan23.yml — **Stale (7.7 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: check the cron syntax, ensure the workflow is enabled, and manually trigger a test run.

---

**Note:** I cannot see your local machine; if the workflows rely on local-only secrets, self‑hosted runners, or files not committed to the repo, those would also prevent runs but aren’t visible here.
