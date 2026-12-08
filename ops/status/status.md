# Backup AI status

Generated 2026-12-08 10:53 La Paz (2026-12-08T14:53:34Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 109.9 h (schedule allows 30.0 h)
- plan23.yml: no run for 7.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.8 | 3.0 |
| plan10.yml | manual-only | 589.1 | - |
| plan11.yml | manual-only | 145.0 | - |
| plan15.yml | manual-only | 469.2 | - |
| plan16.yml | manual-only | 459.6 | - |
| plan17.yml | manual-only | 459.6 | - |
| plan18.yml | manual-only | 439.9 | - |
| plan19.yml | running | 1.8 | 3.0 |
| plan20.yml | manual-only | 137.8 | - |
| plan21.yml | stale | 109.9 | 30.0 |
| plan22.yml | manual-only | 138.9 | - |
| plan23.yml | stale | 7.2 | 3.0 |
| plan24.yml | failed | 16.0 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 470.3 | - |
| probe19.yml | manual-only | 300.8 | - |
| probe22.yml | manual-only | 145.1 | - |
| tradebot-scan.yml | ok | 3.0 | 26.5 |
| tradebot-settle.yml | ok | 8.6 | 26.0 |
| trial-scan-backstop.yml | ok | 3.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T14:53:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-08T14:45:02Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 141.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 119.9 | - |
| trial | ok | 2026-12-08T06:15:58Z | 8.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-08**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The job then proceeds to commit/push, which succeeds on retry, but the artifact upload failure marks the run as failed.

**Next step:** Fix the workflow file so the artifact path is an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` rewritten without `..`).

---

### plan21.yml — **Stale (109.9 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: GitHub Actions scheduler backlog, workflow disabled/edited, or runner queue delays.

**Next step:** Check the workflow’s “Runs” tab for any recent “queued” or “skipped” entries. If none, manually trigger a run (Actions → plan21.yml → Run workflow) to verify it still works; then confirm the cron schedule in the YAML is correct.

---

### plan23.yml — **Stale (7.2 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: inspect recent run history, manually trigger once, verify cron expression.

---

**Note:** I cannot see your local PC; if the schedules rely on a self-hosted runner that is offline, that would also explain the staleness.
