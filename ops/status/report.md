**GitHub Actions Status Report — 2026-12-08**

### plan24.yml — **Failed**
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects (“Relative pathing '.' and '..' is not allowed”). The job then proceeds to commit/push, which succeeds on retry, but the artifact upload failure marks the run as failed.

**Next step:** Fix the workflow file so the artifact path is an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` rewritten without `..`).

---

### plan21.yml — **Stale (109.9 h since last run, schedule allows 30 h)**
**Likely cause:** The scheduled trigger did not fire. Common reasons: GitHub Actions scheduler backlog, workflow disabled/edited, or runner queue delays.

**Next step:** Check the workflow’s “Runs” tab for any recent “queued” or “skipped” entries. If none, manually trigger a run (Actions → plan21.yml → Run workflow) to verify it still works; then confirm the cron schedule in the YAML is correct.

---

### plan23.yml — **Stale (7.2 h since last run, schedule allows 3 h)**
**Likely cause:** Same class of issue as plan21 — scheduled trigger missed its window.

**Next step:** Same as plan21: inspect recent run history, manually trigger once, verify cron expression.

---

**Note:** I cannot see your local PC; if the schedules rely on a self-hosted runner that is offline, that would also explain the staleness.
