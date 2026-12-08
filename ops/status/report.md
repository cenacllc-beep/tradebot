**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 101.5 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) either isn’t firing or the workflow was disabled/edited. GitHub Actions can skip scheduled runs if the repo has no recent activity, if the cron syntax is invalid, or if the workflow file was moved/renamed.

**Next step**  
Open the workflow file in the repo (`.github/workflows/plan21.yml`) and verify:  
- `on.schedule.cron` is valid and not commented out.  
- The workflow isn’t disabled in the UI (Actions → plan21 → “Disable workflow” not clicked).  
- The repo has had at least one push in the last 60 days (GitHub pauses cron on completely inactive repos).  
If all looks correct, manually trigger a run (Actions → plan21 → “Run workflow”) to un-stick it.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
The `actions/upload-artifact` step received a path containing `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions rejects relative pathing (`..` or `.`) in the `path` input. The step fails, which marks the job failed even though the later git commit/push steps succeeded.

**Next step**  
Edit the workflow (`.github/workflows/plan24.yml`) and change the `path` for `actions/upload-artifact` to an absolute path without `..`, e.g.:
```yaml
path: /home/runner/work/tradebot/plan24_store
```
or use `${{ github.workspace }}/../plan24_store` (but note `${{ github.workspace }}` is `/home/runner/work/tradebot/tradebot`, so you’d still need `..`). Simplest: write the store inside the workspace (e.g. `plan24_store`) and upload `plan24_store`.

---

**Note** — I cannot see your local PC. If `plan21.yml`’s cron depends on a local runner or a machine that was offline, that would also explain the gap.
