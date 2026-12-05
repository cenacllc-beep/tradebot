**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 35 h, schedule expects ≤ 30 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: cron syntax error in the workflow, GitHub Actions scheduler delay, or the workflow file was changed and not re-registered.

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule.cron` line. Then manually trigger a run from the Actions tab to confirm it executes. If it runs manually, the cron expression or GitHub’s scheduler is the issue.

---

### 2. `plan24.yml` — **failed** (latest run error)
**Likely cause**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push succeeds after a rebase, but the job fails because the upload step errored.

**Suggested next step**  
Edit the workflow (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved via `run: echo "STORE_PATH=$(realpath ../plan24_store)" >> $GITHUB_ENV`). Do not use `..` directly in the `path:` field.

---

**Note** — I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also need checking.
