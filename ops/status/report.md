**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 98 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger (cron) isn’t firing — workflow may be disabled, cron syntax wrong, or GitHub’s scheduler delayed.  
**Next step:** Open the workflow file, confirm `on.schedule.cron` is correct and the workflow isn’t disabled in the Actions UI; if it looks fine, trigger a manual run to unblock.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects.  
**Next step:** Edit the workflow to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) so no `..` appears.

---

### 3. `tradebot-settle.yml` — stale (no run for 26.3 h, schedule allows 26 h)
**Likely cause:** Slight scheduler drift or a missed cron tick; the workflow is only ~0.3 h overdue.  
**Next step:** Verify the cron schedule in the file and that the workflow is enabled; if both are correct, a manual run will reset the timer — otherwise investigate scheduler health.

---

*Note: I cannot see your local PC; if any workflow relies on a self-hosted runner or local secrets, check that machine’s connectivity and runner status.*
