# Backup AI status

Generated 2026-12-05 04:21 La Paz (2026-12-05T08:21:08Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 31.4 h (schedule allows 30.0 h)
- plan23.yml: no run for 7.4 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.3 | 3.0 |
| plan10.yml | manual-only | 510.6 | - |
| plan11.yml | manual-only | 66.5 | - |
| plan15.yml | manual-only | 390.6 | - |
| plan16.yml | manual-only | 381.0 | - |
| plan17.yml | manual-only | 381.0 | - |
| plan18.yml | manual-only | 361.4 | - |
| plan19.yml | ok | 6.6 | 3.0 |
| plan20.yml | manual-only | 59.2 | - |
| plan21.yml | stale | 31.4 | 30.0 |
| plan22.yml | manual-only | 60.4 | - |
| plan23.yml | stale | 7.4 | 3.0 |
| plan24.yml | failed | 14.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 391.8 | - |
| probe19.yml | manual-only | 222.2 | - |
| probe22.yml | manual-only | 66.5 | - |
| tradebot-scan.yml | ok | 7.0 | 26.5 |
| tradebot-settle.yml | ok | 7.0 | 26.0 |
| trial-scan-backstop.yml | ok | 7.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T07:59:08Z | 0.4 | 6 |
| research/data/plan19 | ok | 2026-12-05T07:05:29Z | 1.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 63.2 | - |
| research/results | info | 2026-12-03T14:59:39Z | 41.4 | - |
| trial | ok | 2026-12-05T01:23:51Z | 7.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 31.4 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler latency, the workflow file was edited and lost its `on.schedule` block, or the repository’s Actions minutes/quota were exhausted.  
**Next step:** Open the workflow file in the browser, confirm the `on.schedule` cron is present and correct, then manually trigger a run (Actions → plan21 → “Run workflow”) to verify it executes.

---

### 2. `plan23.yml` — stale (no run for 7.4 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, missing/incorrect cron, or quota exhaustion.  
**Next step:** Same as above: inspect the workflow’s `on.schedule`, then manually trigger a test run.

---

### 3. `plan24.yml` — failed (run 47392879220)
**Likely cause:** The artifact-upload step uses a path containing `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions rejects relative paths with `.` or `..`. The step fails, which marks the job failed even though the later git commit/push/rebase succeeded.  
**Next step:** Edit the workflow (`.github/workflows/plan24.yml`) and change the `path:` input of `actions/upload-artifact` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` if the store is written there, or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use `actions/upload-artifact@v4` with a workspace-relative path). Re-run the workflow after the fix.

---

**Note:** I cannot see your local machine. If the scheduled workflows (plan21, plan23) still don’t fire after a manual run succeeds, the issue may be on GitHub’s side (scheduler, quota, or repository settings).
