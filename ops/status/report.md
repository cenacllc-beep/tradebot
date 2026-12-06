**GitHub Actions Status Report — 2026-12-06**

### 1. plan21.yml — stale (no run for 51.3 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue starvation).  
**Next step:** Open the workflow file and verify the `on.schedule` cron expression; then manually trigger a run from the Actions UI to confirm it executes.

### 2. plan23.yml — stale (no run for 4.3 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — schedule not firing or runner not picking it up.  
**Next step:** Check the cron schedule in `plan23.yml` and run it manually once to verify.

### 3. plan24.yml — failed (run 47551081509)
**Likely cause:** Two sequential errors in the log:
1. **Artifact upload failed** — `actions/upload-artifact` rejected the path `../plan24_store` because relative `..` paths are not allowed.
2. **Git push rejected** — the runner tried to push before pulling remote changes; the subsequent rebase + push succeeded, but the job had already failed due to the artifact error.

**Next step:** Fix the artifact path in the workflow (use an absolute path or `${{ github.workspace }}/../plan24_store` without `..`). Re‑run the workflow; the git push/retry logic appears to work once the artifact step passes.

---

*Note: I cannot see your local PC — if the schedules rely on a self‑hosted runner that’s offline, that would also explain the staleness.*
