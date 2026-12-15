# Backup AI status

Generated 2026-12-15 05:28 La Paz (2026-12-15T09:28:00Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 12.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 13.0 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.0 | 3.0 |
| plan10.yml | manual-only | 751.7 | - |
| plan11.yml | manual-only | 307.6 | - |
| plan15.yml | manual-only | 631.7 | - |
| plan16.yml | manual-only | 622.1 | - |
| plan17.yml | manual-only | 622.1 | - |
| plan18.yml | manual-only | 602.5 | - |
| plan19.yml | stale | 17.9 | 3.0 |
| plan20.yml | manual-only | 300.4 | - |
| plan21.yml | ok | 10.5 | 30.0 |
| plan22.yml | manual-only | 301.5 | - |
| plan23.yml | running | 4.4 | 3.0 |
| plan24.yml | failed | 2.8 | 30.0 |
| plan26.yml | manual-only | 134.8 | - |
| plan27.yml | manual-only | 18.8 | - |
| plan28.yml | ok | 19.0 | 28.4 |
| plan29.yml | manual-only | 134.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 632.9 | - |
| probe19.yml | manual-only | 463.3 | - |
| probe22.yml | manual-only | 307.7 | - |
| probe27.yml | manual-only | 139.8 | - |
| tradebot-scan.yml | ok | 12.2 | 26.5 |
| tradebot-settle.yml | ok | 25.2 | 26.0 |
| trial-scan-backstop.yml | ok | 12.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T09:27:10Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-14T20:25:21Z | 13.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 304.3 | - |
| research/results | info | 2026-12-14T19:10:08Z | 14.3 | - |
| trial | ok | 2026-12-14T08:16:10Z | 25.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 12.7 h, schedule expects ≤ 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire, or the workflow was disabled/paused.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If the cron looks correct, trigger a manual run to verify it executes.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** Two issues in the same run:
1. **Artifact upload failed** — `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
2. **Git push rejected** — remote had new commits; the retry logic rebased and pushed successfully, but the job had already failed on the artifact step.

**Next step:** Fix the artifact path to be a simple relative path (e.g., `plan24_store` or `../plan24_store` from the repo root) without `..` traversal. After that, re-run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 13.0 h ago, limit 3 h)
**Likely cause:** Directly tied to Problem 1 — the plan19 workflow that updates this data hasn’t run.  
**Next step:** Resolve Problem 1; the data commit should resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the cron schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
