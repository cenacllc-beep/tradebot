**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 65.2 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) either didn’t fire or the workflow was disabled/paused. Since the schedule permits a run every 30 h, a 65 h gap means at least two expected runs were missed.

**Suggested next step**  
Check the workflow’s “Runs” tab on GitHub: verify the cron expression is correct, the workflow file hasn’t been renamed/moved, and the repository’s Actions permissions allow scheduled runs. If everything looks correct, manually trigger a run (Run workflow → “Run workflow”) to unblock the schedule.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
Two issues in the same run:
1. **Artifact upload failed** — `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
2. **Data fetch incomplete** — The download step logged `market_days: 88` still to fetch and “failed this run (tried again later)”.

The git push initially failed (rejected non-fast-forward) but succeeded after rebase; the job still failed because the artifact step errored out.

**Suggested next step**  
Fix the artifact path in the workflow: use an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace before upload). After that, re-run the workflow; the data-fetch retry logic should pick up the remaining 88 market days on the next execution.

---

**Note** — I cannot see your local PC. If the cron for `plan21.yml` relies on a local trigger (e.g., a self-hosted runner that was offline), the stale state may originate there.
