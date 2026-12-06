**GitHub Actions Status Report — 2026-12-06**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The job then proceeds to commit/push, but the workflow is marked failed because the artifact upload step errored.

**Next step:** In the workflow file, change the artifact `path` to an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path via `realpath`).

---

### plan21.yml — **Stale (62.2 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: workflow file syntax error, schedule cron mis‑configured, GitHub Actions service delay, or the workflow was disabled/renamed.

**Next step:** Open the workflow file and verify the `on.schedule.cron` expression is valid and the file is in `.github/workflows/`. Then manually trigger a run (Actions → plan21.yml → “Run workflow”) to confirm it executes.

---

### plan23.yml — **Stale (7.7 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: check the cron syntax, ensure the workflow is enabled, and manually trigger a test run.

---

**Note:** I cannot see your local machine; if the workflows rely on local-only secrets, self‑hosted runners, or files not committed to the repo, those would also prevent runs but aren’t visible here.
