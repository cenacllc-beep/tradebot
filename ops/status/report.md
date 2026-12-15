**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 9.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing — possibly the workflow is disabled, the cron syntax is wrong, or the runner queue is stuck.  
**Next step:** Open the workflow file in the repo and verify it’s enabled and the `on.schedule.cron` expression is correct. Then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload error:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push race:** The first push was rejected (remote had new commits), but the retry logic rebased and pushed successfully on the second attempt — so the push itself recovered.

**Next step:** Fix the artifact path. Use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; write the store inside `$GITHUB_WORKSPACE` or use `actions/upload-artifact`’s `path` with a relative path that stays under the workspace). The git retry logic is fine — no change needed there.

---

### 3. `research/data/plan19` — stale (last commit 9.6 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — if `plan19.yml` doesn’t run, it can’t commit fresh data.  
**Next step:** Resolve problem #1; the data commit will resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the workflow files look correct but runs still don’t start, check GitHub’s Actions UI for any repository-level “Actions permissions” or runner-group restrictions that could block scheduled runs.
