# Backup AI status

Generated 2026-12-10 10:11 La Paz (2026-12-10T14:11:00Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 4.8 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)
- research/data/plan19 last committed 4.8 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.5 | 3.0 |
| plan10.yml | manual-only | 636.4 | - |
| plan11.yml | manual-only | 192.3 | - |
| plan15.yml | manual-only | 516.5 | - |
| plan16.yml | manual-only | 506.9 | - |
| plan17.yml | manual-only | 506.9 | - |
| plan18.yml | manual-only | 487.2 | - |
| plan19.yml | stale | 10.1 | 3.0 |
| plan20.yml | manual-only | 185.1 | - |
| plan21.yml | ok | 19.0 | 30.0 |
| plan22.yml | manual-only | 186.2 | - |
| plan23.yml | running | 4.6 | 3.0 |
| plan24.yml | failed | 14.1 | 30.0 |
| plan26.yml | manual-only | 19.6 | - |
| plan27.yml | manual-only | 3.9 | - |
| plan28.yml | ok | 3.4 | 28.4 |
| plan29.yml | manual-only | 19.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 517.6 | - |
| probe19.yml | manual-only | 348.1 | - |
| probe22.yml | manual-only | 192.4 | - |
| probe27.yml | manual-only | 24.5 | - |
| tradebot-scan.yml | ok | 20.1 | 26.5 |
| tradebot-settle.yml | ok | 6.3 | 26.0 |
| trial-scan-backstop.yml | ok | 6.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T14:10:28Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-10T09:25:22Z | 4.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 189.1 | - |
| research/results | info | 2026-12-10T14:04:51Z | 0.1 | - |
| trial | ok | 2026-12-10T07:54:13Z | 6.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-10 14:11 UTC**

---

### 1. `plan19.yml` — stale (no run for 4.8 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled by mistake).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:  
- **Artifact upload failed** — the path `/home/runner/work/tradebot/tradebot/../plan24_store` uses `..`, which GitHub Actions no longer allows.  
- **Git push initially rejected** (concurrent push), but the rebase/retry succeeded; the workflow still marked failed because the upload step errored.  
**Next step:** Fix the artifact path to be relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..`), then re‑run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 4.8 h ago, limit 3 h)
**Likely cause:** The plan19 workflow that commits fresh data hasn’t run (same root cause as #1).  
**Next step:** Once the plan19 workflow runs successfully (see #1), the data commit will update automatically. No separate action needed.

---

**Note:** I cannot see your local PC; if the plan19 schedule relies on a local trigger or a self‑hosted runner that’s offline, that would also explain the stall.
