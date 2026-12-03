**Status Report — 2026-12-03 03:01 UTC**

### 1. `live20.yml` (stale — no run for 5.4 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis-match, workflow disabled, or GitHub Actions quota/execution delay).  
**Next step:** Open the workflow in the Actions tab, check “Run workflow” → “Run workflow” manually once; if it runs, the schedule config is the issue.

### 2. `plan19.yml` (stale — no run for 5.6 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger not executing.  
**Next step:** Same as above: trigger a manual run to confirm the workflow itself works, then inspect the cron syntax and repository Actions settings.

### 3. `research/data/plan19` (stale — last commit 5.6 h ago, limit 3 h)
**Likely cause:** The job that commits fresh data (`plan19.yml`) hasn’t run, so no new commit was pushed.  
**Next step:** Fix #2 first; once `plan19.yml` runs successfully, the data commit should resume automatically.

---

**Note:** Your PC isn’t visible from here. If the workflows rely on a self-hosted runner on your machine, the runner may be offline — check that separately.
