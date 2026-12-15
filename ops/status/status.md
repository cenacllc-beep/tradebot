# Backup AI status

Generated 2026-12-14 22:33 La Paz (2026-12-15T02:33:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 5.8 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 6.1 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.0 | 3.0 |
| plan10.yml | manual-only | 744.8 | - |
| plan11.yml | manual-only | 300.7 | - |
| plan15.yml | manual-only | 624.8 | - |
| plan16.yml | manual-only | 615.2 | - |
| plan17.yml | manual-only | 615.2 | - |
| plan18.yml | manual-only | 595.6 | - |
| plan19.yml | stale | 11.0 | 3.0 |
| plan20.yml | manual-only | 293.4 | - |
| plan21.yml | ok | 3.6 | 30.0 |
| plan22.yml | manual-only | 294.6 | - |
| plan23.yml | running | 0.6 | 3.0 |
| plan24.yml | failed | 25.6 | 30.0 |
| plan26.yml | manual-only | 128.0 | - |
| plan27.yml | manual-only | 11.9 | - |
| plan28.yml | ok | 12.1 | 28.4 |
| plan29.yml | manual-only | 127.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 626.0 | - |
| probe19.yml | manual-only | 456.4 | - |
| probe22.yml | manual-only | 300.8 | - |
| probe27.yml | manual-only | 132.9 | - |
| tradebot-scan.yml | ok | 5.3 | 26.5 |
| tradebot-settle.yml | ok | 18.3 | 26.0 |
| trial-scan-backstop.yml | ok | 5.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T02:30:08Z | 0.1 | 6 |
| research/data/plan19 | stale | 2026-12-14T20:25:21Z | 6.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 297.4 | - |
| research/results | info | 2026-12-14T19:10:08Z | 7.4 | - |
| trial | ok | 2026-12-14T08:16:10Z | 18.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire. Common reasons: the workflow file was edited and not re‑enabled, the repository’s Actions permissions were changed, or GitHub’s scheduler skipped a run.  
**Next step:** Open the workflow run history for `plan19.yml`; if the last run is >3 h ago, manually trigger it once (Actions → plan19.yml → Run workflow) to verify it executes. If it runs, the scheduler should resume.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload step failed** with `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.` The `path` input for `actions/upload-artifact` uses a relative `..` path, which the action now rejects.
- **Git push initially rejected** due to a concurrent push (another job/commit updated `main` between fetch and push). The retry logic rebased and pushed successfully, but the job had already failed because the artifact step errored.

**Next step:** Fix the artifact path in `plan24.yml` — use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or set `PLAN24_STORE` to a path inside the workspace). After fixing, re‑run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 6.1 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (problem 1), no new commits have been pushed.  
**Next step:** Resolving problem 1 will automatically refresh this data. No separate action needed.

---

**Note:** Your local PC isn’t visible from here. If the scheduled runs depend on a self‑hosted runner that’s offline, that would also explain the staleness — check the runner status in Settings → Actions → Runners.
