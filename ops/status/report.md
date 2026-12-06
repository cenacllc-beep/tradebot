**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — **stale** (no run for 47.5 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (likely a `cron` entry) either isn’t firing or the workflow file has a syntax/permission issue that prevents it from being queued. Since it’s been >47 h since the last run, the schedule is effectively broken.

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify:
- The `on.schedule.cron` expression is valid and matches the intended 30 h window.
- The workflow isn’t gated by a `if:` condition that evaluates false.
- The repository’s Actions permissions allow scheduled runs (Settings → Actions → General → “Allow GitHub Actions to create and approve pull requests” etc.).
- Manually trigger a run via the Actions UI to confirm the workflow itself executes.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
Two errors appear in the log, but the **artifact upload failure** is the blocker:

```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.
```

The `actions/upload-artifact` step uses a path containing `..`, which GitHub Actions rejects. The subsequent git push initially failed due to a race condition (“fetch first”), but the retry logic handled it and the push succeeded on the second attempt.

**Suggested next step**  
Fix the artifact path in the workflow:
- Change `path: /home/runner/work/tradebot/tradebot/../plan24_store` to an absolute path inside the workspace, e.g. `path: ${{ github.workspace }}/../plan24_store` **or** move/copy the store into `$GITHUB_WORKSPACE/plan24_store` before the upload step.
- Re-run the workflow (or wait for the next schedule) to confirm the upload succeeds.

---

**Note** — I cannot see your local PC; if the schedule for `plan21.yml` depends on a local runner or a machine that was offline, that would also explain the stall. Check the runner status in Settings → Actions → Runners.
