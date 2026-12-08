**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.1 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑match, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

---

### 2. `plan21.yml` — stale (no run for 106.2 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as plan19 — scheduled trigger not firing for an extended period.  
**Next step:** Inspect `plan21.yml`’s schedule and enabled state. Because the gap is large, also verify the repository’s Actions permissions and any org‑level runner limits that could block queued runs.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects. The step fails, and although the subsequent git pull/rebase/push succeeds, the job is marked failed because the artifact upload error aborts the run.  
**Next step:** In the workflow, change the artifact `path` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` after `cd`‑ing to the correct directory). Do not use `..` in the path.

---

### 4. `research/data/plan19` — stale (last commit 4.1 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run in 4.1 h, no new commit has been pushed.  
**Next step:** Fix the `plan19.yml` scheduling issue (item 1). Once the workflow runs again, the data commit should refresh automatically. No separate action needed on the data folder itself.

---

**Note:** I cannot see your local PC. If the scheduled workflows rely on a self‑hosted runner that runs on your machine, confirm that runner is online and not paused.
