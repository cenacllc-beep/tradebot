# Backup AI status

Generated 2026-12-13 16:40 La Paz (2026-12-13T20:40:01Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 6.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
- research/data/plan19 last committed 6.2 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.4 | 3.0 |
| plan10.yml | manual-only | 714.9 | - |
| plan11.yml | manual-only | 270.8 | - |
| plan15.yml | manual-only | 594.9 | - |
| plan16.yml | manual-only | 585.4 | - |
| plan17.yml | manual-only | 585.3 | - |
| plan18.yml | manual-only | 565.7 | - |
| plan19.yml | stale | 11.6 | 3.0 |
| plan20.yml | manual-only | 263.6 | - |
| plan21.yml | ok | 0.6 | 30.0 |
| plan22.yml | manual-only | 264.7 | - |
| plan23.yml | running | 3.1 | 3.0 |
| plan24.yml | failed | 19.5 | 30.0 |
| plan26.yml | manual-only | 98.0 | - |
| plan27.yml | running | 2.1 | - |
| plan28.yml | ok | 7.1 | 28.4 |
| plan29.yml | manual-only | 98.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 596.1 | - |
| probe19.yml | manual-only | 426.5 | - |
| probe22.yml | manual-only | 270.9 | - |
| probe27.yml | manual-only | 103.0 | - |
| tradebot-scan.yml | ok | 1.4 | 26.5 |
| tradebot-settle.yml | ok | 12.9 | 26.0 |
| trial-scan-backstop.yml | ok | 1.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T20:39:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-13T14:25:22Z | 6.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 267.5 | - |
| research/results | info | 2026-12-13T17:45:33Z | 2.9 | - |
| trial | ok | 2026-12-13T07:44:12Z | 12.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 6.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler can skip runs if the repo is quiet, or the cron expression may be misconfigured).  
**Next step:** Check the workflow’s `on.schedule` cron syntax; manually trigger a run from the Actions tab to verify it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload failed:** `actions/upload-artifact` rejects the path `../plan24_store` because `..` is not allowed.
- **Git push rejected:** Remote had new commits; the retry/rebase logic ran but the job still failed (likely because the upload step errored first).  
**Next step:** Change the artifact path to an absolute path or a path inside the workspace (e.g., `${{ github.workspace }}/plan24_store`). Re-run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 6.2 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running — no workflow run means no new data commit.  
**Next step:** Fix #1 above; once `plan19.yml` runs successfully, the data commit should resume automatically.

---

**Note:** I cannot see your local PC. If the scheduler issue persists after verifying the cron syntax, it may be a GitHub-side delay — check the Actions “Timing” tab for any queued runs.
