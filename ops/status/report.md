**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backed up).  
**Next step:** Open the workflow in the Actions tab, verify the `on.schedule` cron expression, and manually re‑run once to confirm it executes.

---

### 2. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Check the workflow’s schedule and recent run history; trigger a manual run to unblock.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids `..` in artifact paths. The step errored, which marked the run failed (the later git rebase/push succeeded but the job had already failed).  
**Next step:** Edit the workflow (or the called script) so the artifact `path` uses an absolute path or a path relative to the workspace root without `..` (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use a symlink).

---

### 4. `research/data/plan19` — stale (last commit 3.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run (see #2), no new commit was pushed.  
**Next step:** Resolving #2 (get `plan19.yml` running again) will automatically refresh this data on the next successful run.

---

**Note:** I cannot see your local machine; if any of the above workflows depend on local secrets, environment files, or manual triggers, those would need to be checked on your PC.
