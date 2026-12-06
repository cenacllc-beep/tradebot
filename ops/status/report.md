**Status Report — GitHub Actions Issues**

---

### 1. `plan21.yml` — Stale (no run for 58.7 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire — common reasons are a mis‑written cron, the workflow file being disabled, or GitHub’s scheduler backlog.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan23.yml` — Stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, cron error, or workflow disabled.  
**Next step:** Check the cron syntax in `plan23.yml` and run it manually once to prove it works.

---

### 3. `plan24.yml` — Failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects paths containing `..`. The job failed at artifact upload, even though the later git commit/push succeeded after a rebase.  
**Next step:** Edit the workflow to use an absolute or workspace‑relative path without `..` (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace), then re‑run.

---

**Note:** All three issues are on the GitHub Actions side; nothing indicates a problem on your local PC.
