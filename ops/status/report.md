**Status Report — GitHub Actions Problems**

---

### 1. `plan24.yml` — latest run failed
**Likely cause**  
The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions now rejects relative paths with `..`. The step fails, so the job ends with a failure status even though the later git commit/push/rebase sequence succeeds.

**Suggested next step**  
Change the artifact `path` in the workflow to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside `${{ github.workspace }}`). Re-run the workflow to confirm the upload succeeds.

---

### 2. `tradebot-settle.yml` — no run for 27.3 h (schedule allows 26.0 h)
**Likely cause**  
The scheduled trigger hasn’t fired in over 27 hours. Common reasons: the workflow file was edited and not pushed to `main`, the schedule cron expression is incorrect, or GitHub Actions scheduler experienced a delay.

**Suggested next step**  
Check the workflow file on `main` to verify the `on.schedule.cron` line is present and correct. Then manually trigger a run (Actions → “Run workflow”) to confirm it executes. If it runs manually, the scheduler will resume on its next interval.

---

**Note** — I cannot see your local machine; if the `plan24.yml` path fix requires a local edit, you’ll need to push that change from your PC.
