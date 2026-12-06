**GitHub Actions Status Report — 2026-12-06**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions now rejects (“Relative pathing '.' and '..' is not allowed”). The job downloads data and commits successfully, but the artifact upload fails, causing the run to be marked failed.

**Next step:** Edit the workflow to use an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` or move the store inside the repo) for the `path:` input of `actions/upload-artifact`.

---

### plan21.yml — **Stale (68.7 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: GitHub Actions scheduler backlog, workflow file syntax error, or the workflow was disabled/renamed.

**Next step:** Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule` cron expression is valid and the workflow is not disabled. Then manually trigger a run (Actions → plan21 → “Run workflow”) to confirm it executes.

---

### plan23.yml — **Stale (4.5 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: check the cron schedule in `.github/workflows/plan23.yml`, ensure the workflow is enabled, and manually trigger a test run.

---

**Note:** I cannot see your local machine; if the workflows depend on local secrets, self-hosted runners, or files only present on your PC, those would need local verification.
