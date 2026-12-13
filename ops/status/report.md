**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 6.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler can skip runs if the repo is quiet, or the cron expression may be misconfigured).  
**Next step:** Check the workflow’s `on.schedule` cron syntax; manually trigger a run from the Actions tab to verify it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload failed:** `actions/upload-artifact` rejects the path `../plan24_store` because `..` is not allowed.
- **Git push rejected:** Remote had new commits; the retry/rebase logic ran but the job still failed (likely because the upload step errored first).  
**Next step:** Change the artifact path to an absolute path or a path inside the workspace (e.g., `${{ github.workspace }}/plan24_store`). Re-run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 6.2 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running — no workflow run means no new data commit.  
**Next step:** Fix #1 above; once `plan19.yml` runs successfully, the data commit should resume automatically.

---

**Note:** I cannot see your local PC. If the scheduler issue persists after verifying the cron syntax, it may be a GitHub-side delay — check the Actions “Timing” tab for any queued runs.
