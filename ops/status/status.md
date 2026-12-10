# Backup AI status

Generated 2026-12-09 23:33 La Paz (2026-12-10T03:33:00Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 5
- plan19.yml: no run for 9.4 h (schedule allows 3.0 h)
- plan23.yml: no run for 6.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
- plan27.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48375840500)
- research/data/plan19 last committed 9.5 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.8 | 3.0 |
| plan10.yml | manual-only | 625.8 | - |
| plan11.yml | manual-only | 181.7 | - |
| plan15.yml | manual-only | 505.8 | - |
| plan16.yml | manual-only | 496.2 | - |
| plan17.yml | manual-only | 496.2 | - |
| plan18.yml | manual-only | 476.6 | - |
| plan19.yml | stale | 14.9 | 3.0 |
| plan20.yml | manual-only | 174.4 | - |
| plan21.yml | ok | 8.4 | 30.0 |
| plan22.yml | manual-only | 175.6 | - |
| plan23.yml | stale | 6.7 | 3.0 |
| plan24.yml | failed | 3.4 | 30.0 |
| plan26.yml | manual-only | 8.9 | - |
| plan27.yml | failed | 3.6 | - |
| plan28.yml | ok | 13.0 | 28.4 |
| plan29.yml | manual-only | 8.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 506.9 | - |
| probe19.yml | manual-only | 337.4 | - |
| probe22.yml | manual-only | 181.8 | - |
| probe27.yml | manual-only | 13.8 | - |
| tradebot-scan.yml | ok | 9.5 | 26.5 |
| tradebot-settle.yml | ok | 23.6 | 26.0 |
| trial-scan-backstop.yml | ok | 9.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T03:14:30Z | 0.3 | 6 |
| research/data/plan19 | stale | 2026-12-09T18:05:23Z | 9.5 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 178.4 | - |
| research/results | info | 2026-12-09T23:48:02Z | 3.7 | - |
| trial | ok | 2026-12-09T03:59:25Z | 23.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems (2026-12-10T03:33Z)**

---

### 1. `plan19.yml` — **stale** (no run for 9.4 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) isn’t firing — workflow may be disabled, the cron expression may be wrong, or GitHub’s scheduler is delayed.  
**Next step:** Open the Actions tab → `plan19.yml` → verify “Enable workflow” is on and the `on.schedule.cron` value is correct. If both look fine, trigger a manual run to confirm the workflow itself works.

---

### 2. `plan23.yml` — **stale** (no run for 6.7 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan19 — scheduler not triggering.  
**Next step:** Same check: confirm workflow is enabled and cron syntax is valid; do a manual run to test.

---

### 3. `plan24.yml` — **failed** (run 48164655475)
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The git push also hit a race (rejected, then rebased and succeeded), but the artifact upload failure marks the run red.  
**Next step:** In the workflow file, change the artifact `path` to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path inside `$GITHUB_WORKSPACE`) so it contains no `..`.

---

### 4. `plan27.yml` — **failed** (run 48375840500)
**Likely cause:** The job starts with a gate check: `git ls-files --error-unmatch research/results/plan27_identity.json` — it exits “not frozen: run freeze first” when that file isn’t tracked. The log cuts off right after, so the freeze step hasn’t been done (or the file was removed).  
**Next step:** Run the project’s freeze procedure (the script that generates/commits `plan27_identity.json`) and push the result, then re-run the workflow.

---

### 5. `research/data/plan19` — **stale** (last commit 9.5 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running — the data refresh step lives in that workflow.  
**Next step:** Fix #1 above; once `plan19.yml` runs successfully, this data path will update automatically.

---

**Note:** I cannot see your local PC. If any of the above workflows depend on local secrets, environment variables, or a manual “freeze” script you run locally, you’ll need to execute those steps on your machine before the corresponding workflow can pass.
