# Backup AI status

Generated 2026-12-15 01:59 La Paz (2026-12-15T05:59:11Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 9.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 9.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.0 | 3.0 |
| plan10.yml | manual-only | 748.2 | - |
| plan11.yml | manual-only | 304.1 | - |
| plan15.yml | manual-only | 628.3 | - |
| plan16.yml | manual-only | 618.7 | - |
| plan17.yml | manual-only | 618.7 | - |
| plan18.yml | manual-only | 599.0 | - |
| plan19.yml | stale | 14.4 | 3.0 |
| plan20.yml | manual-only | 296.9 | - |
| plan21.yml | ok | 7.0 | 30.0 |
| plan22.yml | manual-only | 298.0 | - |
| plan23.yml | running | 0.9 | 3.0 |
| plan24.yml | failed | 29.1 | 30.0 |
| plan26.yml | manual-only | 131.4 | - |
| plan27.yml | manual-only | 15.3 | - |
| plan28.yml | ok | 15.5 | 28.4 |
| plan29.yml | manual-only | 131.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 629.4 | - |
| probe19.yml | manual-only | 459.9 | - |
| probe22.yml | manual-only | 304.2 | - |
| probe27.yml | manual-only | 136.3 | - |
| tradebot-scan.yml | ok | 8.8 | 26.5 |
| tradebot-settle.yml | ok | 21.7 | 26.0 |
| trial-scan-backstop.yml | ok | 9.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T05:58:12Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-14T20:25:21Z | 9.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 300.9 | - |
| research/results | info | 2026-12-14T19:10:08Z | 10.8 | - |
| trial | ok | 2026-12-14T08:16:10Z | 21.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 9.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing — possibly the workflow is disabled, the cron syntax is wrong, or the runner queue is stuck.  
**Next step:** Open the workflow file in the repo and verify it’s enabled and the `on.schedule.cron` expression is correct. Then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload error:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push race:** The first push was rejected (remote had new commits), but the retry logic rebased and pushed successfully on the second attempt — so the push itself recovered.

**Next step:** Fix the artifact path. Use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; write the store inside `$GITHUB_WORKSPACE` or use `actions/upload-artifact`’s `path` with a relative path that stays under the workspace). The git retry logic is fine — no change needed there.

---

### 3. `research/data/plan19` — stale (last commit 9.6 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — if `plan19.yml` doesn’t run, it can’t commit fresh data.  
**Next step:** Resolve problem #1; the data commit will resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the workflow files look correct but runs still don’t start, check GitHub’s Actions UI for any repository-level “Actions permissions” or runner-group restrictions that could block scheduled runs.
