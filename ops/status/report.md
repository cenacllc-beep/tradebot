**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 31.4 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler latency, the workflow file was edited and lost its `on.schedule` block, or the repository’s Actions minutes/quota were exhausted.  
**Next step:** Open the workflow file in the browser, confirm the `on.schedule` cron is present and correct, then manually trigger a run (Actions → plan21 → “Run workflow”) to verify it executes.

---

### 2. `plan23.yml` — stale (no run for 7.4 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, missing/incorrect cron, or quota exhaustion.  
**Next step:** Same as above: inspect the workflow’s `on.schedule`, then manually trigger a test run.

---

### 3. `plan24.yml` — failed (run 47392879220)
**Likely cause:** The artifact-upload step uses a path containing `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions rejects relative paths with `.` or `..`. The step fails, which marks the job failed even though the later git commit/push/rebase succeeded.  
**Next step:** Edit the workflow (`.github/workflows/plan24.yml`) and change the `path:` input of `actions/upload-artifact` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` if the store is written there, or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use `actions/upload-artifact@v4` with a workspace-relative path). Re-run the workflow after the fix.

---

**Note:** I cannot see your local machine. If the scheduled workflows (plan21, plan23) still don’t fire after a manual run succeeds, the issue may be on GitHub’s side (scheduler, quota, or repository settings).
