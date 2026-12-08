# Backup AI status

Generated 2026-12-08 07:12 La Paz (2026-12-08T11:12:08Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 4.1 h (schedule allows 3.0 h)
- plan21.yml: no run for 106.2 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)
- research/data/plan19 last committed 4.1 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.2 | 3.0 |
| plan10.yml | manual-only | 585.4 | - |
| plan11.yml | manual-only | 141.3 | - |
| plan15.yml | manual-only | 465.5 | - |
| plan16.yml | manual-only | 455.9 | - |
| plan17.yml | manual-only | 455.9 | - |
| plan18.yml | manual-only | 436.2 | - |
| plan19.yml | stale | 9.3 | 3.0 |
| plan20.yml | manual-only | 134.1 | - |
| plan21.yml | stale | 106.2 | 30.0 |
| plan22.yml | manual-only | 135.2 | - |
| plan23.yml | running | 3.5 | 3.0 |
| plan24.yml | failed | 12.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 466.6 | - |
| probe19.yml | manual-only | 297.1 | - |
| probe22.yml | manual-only | 141.4 | - |
| tradebot-scan.yml | ok | 19.4 | 26.5 |
| tradebot-settle.yml | ok | 4.9 | 26.0 |
| trial-scan-backstop.yml | ok | 4.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T10:54:08Z | 0.3 | 6 |
| research/data/plan19 | stale | 2026-12-08T07:05:19Z | 4.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 138.1 | - |
| research/results | info | 2026-12-03T14:59:39Z | 116.2 | - |
| trial | ok | 2026-12-08T06:15:58Z | 4.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.1 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑match, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

---

### 2. `plan21.yml` — stale (no run for 106.2 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as plan19 — scheduled trigger not firing for an extended period.  
**Next step:** Inspect `plan21.yml`’s schedule and enabled state. Because the gap is large, also verify the repository’s Actions permissions and any org‑level runner limits that could block queued runs.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects. The step fails, and although the subsequent git pull/rebase/push succeeds, the job is marked failed because the artifact upload error aborts the run.  
**Next step:** In the workflow, change the artifact `path` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` after `cd`‑ing to the correct directory). Do not use `..` in the path.

---

### 4. `research/data/plan19` — stale (last commit 4.1 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run in 4.1 h, no new commit has been pushed.  
**Next step:** Fix the `plan19.yml` scheduling issue (item 1). Once the workflow runs again, the data commit should refresh automatically. No separate action needed on the data folder itself.

---

**Note:** I cannot see your local PC. If the scheduled workflows rely on a self‑hosted runner that runs on your machine, confirm that runner is online and not paused.
