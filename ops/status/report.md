**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 44.9 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler can drift, the workflow file may have a syntax error in the `on.schedule` cron, or the workflow was disabled/renamed.  
**Next step:** Open the workflow file and verify the `on.schedule` cron expression is valid and the workflow is enabled. Then manually trigger a run (Actions → plan21 → Run workflow) to confirm it executes.

---

### 2. `plan23.yml` — stale (no run for 3.9 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler drift, cron syntax, or workflow disabled. The shorter interval makes drift more noticeable.  
**Next step:** Check the cron expression in `plan23.yml` and ensure the workflow is enabled. Manually trigger a run to verify it works.

---

### 3. `plan24.yml` — failed (latest run)
**Likely cause:** Two errors in the log:
1. **Artifact upload failed:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.` — the `path` input for `actions/upload-artifact` uses `..`, which GitHub Actions rejects.
2. **Git push initially rejected** (remote had new commits), but the rebase+retry succeeded (`826173c..0c028b5  HEAD -> main`). The job still failed because the upload-artifact step errored.

**Next step:** In `plan24.yml`, change the `path` for `actions/upload-artifact` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` won’t work; use a path inside the workspace or set `working-directory` so the relative path resolves cleanly). Re-run the workflow after the fix.

---

**Note:** I cannot see your local PC. If the stale workflows are also triggered by a local script or machine that’s offline, that would also explain the gaps.
