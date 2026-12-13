**Status Report — GitHub Actions**

---

### 1. `live20.yml` — stale (no run for 8.1 h, schedule expects ≤ 3 h)
**Likely cause**  
The scheduled trigger didn’t fire or the workflow was disabled/unscheduled. Common reasons: cron syntax error, workflow file moved/renamed, or the repository’s Actions settings disable scheduled runs.

**Next step**  
Open the workflow file (`.github/workflows/live20.yml`) and verify the `on.schedule.cron` line is present and correct. In the repo’s **Settings → Actions → General**, confirm “Allow GitHub Actions to create and approve pull requests” and scheduled workflows are enabled. If both look fine, manually trigger a run from the Actions tab to unblock the schedule.

---

### 2. `plan24.yml` — latest run failed
**Likely cause**  
The `actions/upload-artifact` step failed because the path uses `..`:
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The subsequent git commit/push succeeded after a rebase, but the artifact upload error marks the job as failed.

**Next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input for `actions/upload-artifact` to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do not use `..` in the pattern. Re-run the workflow to confirm the artifact uploads and the job passes.

---

**Note** — The user’s local PC is not visible from here; if either workflow depends on a self-hosted runner or local secrets, check that machine separately.
