**Status Report — GitHub Actions**

---

### 1. `plan23.yml` — stale (no run for 6.5 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: cron syntax error, workflow disabled in the UI, or GitHub’s scheduler delayed/skipped the run. If this workflow uses a self-hosted runner on your PC, the machine may have been offline.

**Next step**  
Open the workflow file and verify the `on.schedule.cron` expression. In the Actions tab, check that the workflow isn’t disabled. If it runs on a self-hosted runner, confirm the runner process is active on your PC.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause**  
The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store`  
GitHub Actions rejects paths containing `..`. The upload step fails, which marks the job failed even though the later git commit/push succeeds.

**Next step**  
Edit the workflow (or the composite action it calls) so the `path` input for `actions/upload-artifact` uses an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path). Do not use `..` in the pattern.

---

**Note** — I cannot see your local machine. If `plan23.yml` relies on a self-hosted runner running on your PC, the staleness may be because that machine was off or the runner service stopped.
