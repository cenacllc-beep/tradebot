# Backup AI status

Generated 2026-12-14 05:35 La Paz (2026-12-14T09:35:23Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- live20.yml: no run for 8.8 h (schedule allows 3.0 h)
- plan19.yml: no run for 3.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 3.5 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 8.8 | 3.0 |
| plan10.yml | manual-only | 727.8 | - |
| plan11.yml | manual-only | 283.7 | - |
| plan15.yml | manual-only | 607.9 | - |
| plan16.yml | manual-only | 598.3 | - |
| plan17.yml | manual-only | 598.3 | - |
| plan18.yml | manual-only | 578.6 | - |
| plan19.yml | stale | 8.8 | 3.0 |
| plan20.yml | manual-only | 276.5 | - |
| plan21.yml | ok | 13.5 | 30.0 |
| plan22.yml | manual-only | 277.6 | - |
| plan23.yml | running | 1.8 | 3.0 |
| plan24.yml | failed | 8.7 | 30.0 |
| plan26.yml | manual-only | 111.0 | - |
| plan27.yml | manual-only | 5.0 | - |
| plan28.yml | ok | 20.0 | 28.4 |
| plan29.yml | manual-only | 111.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 609.0 | - |
| probe19.yml | manual-only | 439.5 | - |
| probe22.yml | manual-only | 283.8 | - |
| probe27.yml | manual-only | 115.9 | - |
| tradebot-scan.yml | ok | 14.3 | 26.5 |
| tradebot-settle.yml | ok | 1.3 | 26.0 |
| trial-scan-backstop.yml | ok | 1.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T09:34:19Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-14T06:05:17Z | 3.5 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 280.5 | - |
| research/results | info | 2026-12-14T09:15:50Z | 0.3 | - |
| trial | ok | 2026-12-14T08:16:10Z | 1.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire — possible cron mis‑match, workflow disabled, or runner queue backlog.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then check the Actions tab for “Workflow runs” to see if any runs are queued or blocked.

---

### 2. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Confirm the cron schedule in `plan19.yml` and look for any recent “disable workflow” actions or runner‑availability alerts.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The artifact upload fails, causing the job to fail even though the later git commit/push succeeds after a rebase.  
**Next step:** Edit the workflow to pass an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) to `actions/upload-artifact`. Do not change any frozen research code or live‑trading files.

---

### 4. `research/data/plan19` — stale (last commit 3.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (see #2), no new commit has been pushed.  
**Next step:** Fix the `plan19.yml` scheduling issue (#2); the data commit will resume automatically once the workflow runs again.

---

**Note:** Your local PC is not visible from here. If any of the above workflows rely on self‑hosted runners on your machine, check that the runner service is online and not rate‑limited.
