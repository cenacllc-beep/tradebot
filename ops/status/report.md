**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.6 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger once to verify the schedule works.

---

### 2. `plan19.yml` — stale (no run for 3.7 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Open the workflow run history; if empty, trigger manually once and confirm the next scheduled run appears.

---

### 3. `plan23.yml` — scheduled but never run
**Likely cause:** Workflow file may have a syntax error, wrong cron, or `on:` block that GitHub doesn’t recognize.  
**Next step:** Validate the YAML (GitHub Actions → “Validate workflow” or push a no‑op commit) and ensure the cron schedule is correct.

---

### 4. `plan24.yml` — latest run failed
**Log evidence:**  
- Data download completed (`download finished`).  
- **Artifact upload step failed:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
- Git commit/push succeeded on retry, but the job failed because the upload step errored.

**Likely cause:** The `actions/upload-artifact` `path` input uses a relative path with `..`, which the action now rejects.  
**Next step:** Edit `plan24.yml` (not a frozen file) and change the artifact `path` to an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace first).

---

### 5. `research/data/plan19` — data stale (last commit 3.7 h ago, limit 3 h)
**Likely cause:** The workflow that updates this data (`plan19.yml`) hasn’t run (see #2), so no new commit was pushed.  
**Next step:** Fix #2; once `plan19.yml` runs successfully, the data commit will appear and the staleness clears.

---

**Note:** I cannot see your local PC. If any of the above workflows depend on a local runner or a self‑hosted machine, check that machine’s connectivity and runner status.
