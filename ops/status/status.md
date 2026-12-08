# Backup AI status

Generated 2026-12-08 17:53 La Paz (2026-12-08T21:53:11Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- live20.yml: no run for 8.8 h (schedule allows 3.0 h)
- plan19.yml: no run for 3.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)
- research/data/plan19 last committed 3.5 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 8.8 | 3.0 |
| plan10.yml | manual-only | 596.1 | - |
| plan11.yml | manual-only | 152.0 | - |
| plan15.yml | manual-only | 476.2 | - |
| plan16.yml | manual-only | 466.6 | - |
| plan17.yml | manual-only | 466.6 | - |
| plan18.yml | manual-only | 446.9 | - |
| plan19.yml | stale | 8.8 | 3.0 |
| plan20.yml | manual-only | 144.8 | - |
| plan21.yml | ok | 5.0 | 30.0 |
| plan22.yml | manual-only | 145.9 | - |
| plan23.yml | running | 1.5 | 3.0 |
| plan24.yml | failed | 0.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 477.3 | - |
| probe19.yml | manual-only | 307.8 | - |
| probe22.yml | manual-only | 152.1 | - |
| tradebot-scan.yml | ok | 6.2 | 26.5 |
| tradebot-settle.yml | ok | 15.6 | 26.0 |
| trial-scan-backstop.yml | ok | 6.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T21:52:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-08T18:25:20Z | 3.5 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 148.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 126.9 | - |
| trial | ok | 2026-12-08T06:15:58Z | 15.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backed up).  
**Next step:** Open the workflow in the Actions tab, verify the `on.schedule` cron expression, and manually re‑run once to confirm it executes.

---

### 2. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Check the workflow’s schedule and recent run history; trigger a manual run to unblock.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids `..` in artifact paths. The step errored, which marked the run failed (the later git rebase/push succeeded but the job had already failed).  
**Next step:** Edit the workflow (or the called script) so the artifact `path` uses an absolute path or a path relative to the workspace root without `..` (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use a symlink).

---

### 4. `research/data/plan19` — stale (last commit 3.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run (see #2), no new commit was pushed.  
**Next step:** Resolving #2 (get `plan19.yml` running again) will automatically refresh this data on the next successful run.

---

**Note:** I cannot see your local machine; if any of the above workflows depend on local secrets, environment files, or manual triggers, those would need to be checked on your PC.
