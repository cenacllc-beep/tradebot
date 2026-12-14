**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire — possible cron mis‑match, workflow disabled, or runner queue backlog.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then check the Actions tab for “Workflow runs” to see if any runs are queued or blocked.

---

### 2. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Confirm the cron schedule in `plan19.yml` and look for any recent “disable workflow” actions or runner‑availability alerts.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The artifact upload fails, causing the job to fail even though the later git commit/push succeeds after a rebase.  
**Next step:** Edit the workflow to pass an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) to `actions/upload-artifact`. Do not change any frozen research code or live‑trading files.

---

### 4. `research/data/plan19` — stale (last commit 3.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (see #2), no new commit has been pushed.  
**Next step:** Fix the `plan19.yml` scheduling issue (#2); the data commit will resume automatically once the workflow runs again.

---

**Note:** Your local PC is not visible from here. If any of the above workflows rely on self‑hosted runners on your machine, check that the runner service is online and not rate‑limited.
