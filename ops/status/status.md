# Backup AI status

Generated 2026-12-02 23:01 La Paz (2026-12-03T03:01:09Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- live20.yml: no run for 5.4 h (schedule allows 3.0 h)
- plan19.yml: no run for 5.6 h (schedule allows 3.0 h)
- research/data/plan19 last committed 5.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 10.9 | 3.0 |
| plan10.yml | manual-only | 457.2 | - |
| plan11.yml | manual-only | 13.2 | - |
| plan15.yml | manual-only | 337.3 | - |
| plan16.yml | manual-only | 327.7 | - |
| plan17.yml | manual-only | 327.7 | - |
| plan18.yml | manual-only | 308.0 | - |
| plan19.yml | stale | 10.9 | 3.0 |
| plan20.yml | manual-only | 5.9 | - |
| plan21.yml | ok | 7.4 | 30.0 |
| plan22.yml | manual-only | 7.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 338.4 | - |
| probe19.yml | manual-only | 168.9 | - |
| probe22.yml | manual-only | 13.2 | - |
| tradebot-scan.yml | ok | 2.1 | 26.5 |
| tradebot-settle.yml | ok | 11.7 | 26.0 |
| trial-scan-backstop.yml | ok | 4.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-02T21:34:16Z | 5.4 | 6 |
| research/data/plan19 | stale | 2026-12-02T21:25:21Z | 5.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 9.9 | - |
| research/results | info | 2026-12-02T21:09:30Z | 5.9 | - |
| trial | ok | 2026-12-03T01:03:38Z | 2.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-03 03:01 UTC**

### 1. `live20.yml` (stale — no run for 5.4 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis-match, workflow disabled, or GitHub Actions quota/execution delay).  
**Next step:** Open the workflow in the Actions tab, check “Run workflow” → “Run workflow” manually once; if it runs, the schedule config is the issue.

### 2. `plan19.yml` (stale — no run for 5.6 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger not executing.  
**Next step:** Same as above: trigger a manual run to confirm the workflow itself works, then inspect the cron syntax and repository Actions settings.

### 3. `research/data/plan19` (stale — last commit 5.6 h ago, limit 3 h)
**Likely cause:** The job that commits fresh data (`plan19.yml`) hasn’t run, so no new commit was pushed.  
**Next step:** Fix #2 first; once `plan19.yml` runs successfully, the data commit should resume automatically.

---

**Note:** Your PC isn’t visible from here. If the workflows rely on a self-hosted runner on your machine, the runner may be offline — check that separately.
