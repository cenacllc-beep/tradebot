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
