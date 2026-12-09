# Backup AI status

Generated 2026-12-09 06:20 La Paz (2026-12-09T10:20:33Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 4.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
- research/data/plan19 last committed 4.3 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.0 | 3.0 |
| plan10.yml | manual-only | 608.6 | - |
| plan11.yml | manual-only | 164.5 | - |
| plan15.yml | manual-only | 488.6 | - |
| plan16.yml | manual-only | 479.0 | - |
| plan17.yml | manual-only | 479.0 | - |
| plan18.yml | manual-only | 459.4 | - |
| plan19.yml | stale | 9.7 | 3.0 |
| plan20.yml | manual-only | 157.2 | - |
| plan21.yml | ok | 17.4 | 30.0 |
| plan22.yml | manual-only | 158.4 | - |
| plan23.yml | running | 4.7 | 3.0 |
| plan24.yml | failed | 12.9 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 489.7 | - |
| probe19.yml | manual-only | 320.2 | - |
| probe22.yml | manual-only | 164.6 | - |
| tradebot-scan.yml | ok | 6.4 | 26.5 |
| tradebot-settle.yml | ok | 6.4 | 26.0 |
| trial-scan-backstop.yml | ok | 6.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T10:20:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-09T06:05:21Z | 4.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 161.2 | - |
| research/results | info | 2026-12-03T14:59:39Z | 139.3 | - |
| trial | ok | 2026-12-09T03:59:25Z | 6.4 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify it works, then confirm the cron expression in the YAML.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload error:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push rejection:** Remote had new commits; the retry logic rebased and pushed successfully, but the artifact failure likely marked the job failed.
**Next step:** Fix the artifact path to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path inside `$GITHUB_WORKSPACE`). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 4.3 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — the plan19 workflow hasn’t run, so no new data commit was made.  
**Next step:** Resolve problem #1; the data commit should resume automatically once the workflow runs.

---

**Note:** All other jobs and data feeds are healthy. No local/PC‑side issues are visible from here.
