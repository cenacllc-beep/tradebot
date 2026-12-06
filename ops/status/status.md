# Backup AI status

Generated 2026-12-06 17:37 La Paz (2026-12-06T21:37:32Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 68.7 h (schedule allows 30.0 h)
- plan23.yml: no run for 4.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.4 | 3.0 |
| plan10.yml | manual-only | 547.9 | - |
| plan11.yml | manual-only | 103.8 | - |
| plan15.yml | manual-only | 427.9 | - |
| plan16.yml | manual-only | 418.3 | - |
| plan17.yml | manual-only | 418.3 | - |
| plan18.yml | manual-only | 398.6 | - |
| plan19.yml | running | 2.4 | 3.0 |
| plan20.yml | manual-only | 96.5 | - |
| plan21.yml | stale | 68.7 | 30.0 |
| plan22.yml | manual-only | 97.7 | - |
| plan23.yml | stale | 4.5 | 3.0 |
| plan24.yml | failed | 3.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 429.0 | - |
| probe19.yml | manual-only | 259.5 | - |
| probe22.yml | manual-only | 103.8 | - |
| tradebot-scan.yml | ok | 7.9 | 26.5 |
| tradebot-settle.yml | ok | 21.1 | 26.0 |
| trial-scan-backstop.yml | ok | 8.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T21:37:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T21:25:20Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 100.5 | - |
| research/results | info | 2026-12-03T14:59:39Z | 78.6 | - |
| trial | ok | 2026-12-06T00:58:45Z | 20.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-06**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions now rejects (“Relative pathing '.' and '..' is not allowed”). The job downloads data and commits successfully, but the artifact upload fails, causing the run to be marked failed.

**Next step:** Edit the workflow to use an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` or move the store inside the repo) for the `path:` input of `actions/upload-artifact`.

---

### plan21.yml — **Stale (68.7 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: GitHub Actions scheduler backlog, workflow file syntax error, or the workflow was disabled/renamed.

**Next step:** Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule` cron expression is valid and the workflow is not disabled. Then manually trigger a run (Actions → plan21 → “Run workflow”) to confirm it executes.

---

### plan23.yml — **Stale (4.5 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: check the cron schedule in `.github/workflows/plan23.yml`, ensure the workflow is enabled, and manually trigger a test run.

---

**Note:** I cannot see your local machine; if the workflows depend on local secrets, self-hosted runners, or files only present on your PC, those would need local verification.
