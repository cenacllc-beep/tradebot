# Backup AI status

Generated 2026-12-09 21:47 La Paz (2026-12-10T01:47:04Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 7.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
- plan27.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48375840500)
- research/data/plan19 last committed 7.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.5 | 3.0 |
| plan10.yml | manual-only | 624.0 | - |
| plan11.yml | manual-only | 179.9 | - |
| plan15.yml | manual-only | 504.1 | - |
| plan16.yml | manual-only | 494.5 | - |
| plan17.yml | manual-only | 494.4 | - |
| plan18.yml | manual-only | 474.8 | - |
| plan19.yml | stale | 13.1 | 3.0 |
| plan20.yml | manual-only | 172.7 | - |
| plan21.yml | ok | 6.6 | 30.0 |
| plan22.yml | manual-only | 173.8 | - |
| plan23.yml | running | 4.9 | 3.0 |
| plan24.yml | failed | 1.7 | 30.0 |
| plan26.yml | manual-only | 7.2 | - |
| plan27.yml | failed | 1.8 | - |
| plan28.yml | ok | 11.2 | 28.4 |
| plan29.yml | manual-only | 7.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 505.2 | - |
| probe19.yml | manual-only | 335.7 | - |
| probe22.yml | manual-only | 180.0 | - |
| probe27.yml | manual-only | 12.1 | - |
| tradebot-scan.yml | ok | 7.7 | 26.5 |
| tradebot-settle.yml | ok | 21.8 | 26.0 |
| trial-scan-backstop.yml | ok | 8.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T01:46:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-09T18:05:23Z | 7.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 176.7 | - |
| research/results | info | 2026-12-09T23:48:02Z | 2.0 | - |
| trial | ok | 2026-12-09T03:59:25Z | 21.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 7.7 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to unblock the data feed.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:  
- **Artifact upload** failed because the path uses `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions no longer allows.  
- **Git push** was initially rejected (remote had new commits), but the log shows the rebase + retry succeeded. The job likely failed on the upload step before the push retry.  
**Next step:** Fix the artifact path to be relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..`). Re‑run the workflow.

---

### 3. `plan27.yml` — failed (latest run)
**Likely cause:** The gate step `git ls-files --error-unmatch research/results/plan27_identity.json` exits 1 because the file isn’t tracked (not “frozen”). The workflow expects the identity file to be committed before the forecast job runs.  
**Next step:** Run the freeze/commit step for `plan27_identity.json` (or whatever produces it) on a clean branch, push it, then re‑run the forecast workflow.

---

### 4. `research/data/plan19` — stale (last commit 7.7 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running — no new data gets committed.  
**Next step:** Resolve #1 above; once `plan19.yml` runs successfully, the data commit will update automatically.

---

**Note:** I cannot see your local PC. If any of these workflows depend on local scripts, secrets, or manual steps run from your machine, verify those are still in place.
