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
