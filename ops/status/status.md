# Backup AI status

Generated 2026-12-04 04:06 La Paz (2026-12-04T08:06:40Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 8.7 h (schedule allows 3.0 h)
- plan23.yml: scheduled but has never run
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)
- research/data/plan19 last committed 8.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.5 | 3.0 |
| plan10.yml | manual-only | 486.3 | - |
| plan11.yml | manual-only | 42.2 | - |
| plan15.yml | manual-only | 366.4 | - |
| plan16.yml | manual-only | 356.8 | - |
| plan17.yml | manual-only | 356.8 | - |
| plan18.yml | manual-only | 337.1 | - |
| plan19.yml | stale | 14.0 | 3.0 |
| plan20.yml | manual-only | 35.0 | - |
| plan21.yml | ok | 7.2 | 30.0 |
| plan22.yml | manual-only | 36.1 | - |
| plan23.yml | no-runs | - | 3.0 |
| plan24.yml | failed | 17.2 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 367.5 | - |
| probe19.yml | manual-only | 198.0 | - |
| probe22.yml | manual-only | 42.3 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 12.1 | 26.0 |
| trial-scan-backstop.yml | ok | 3.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T08:06:09Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-03T23:25:20Z | 8.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 39.0 | - |
| research/results | info | 2026-12-03T14:59:39Z | 17.1 | - |
| trial | ok | 2026-12-04T01:34:30Z | 6.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 8.7 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. Manually trigger a run to verify it works.

---

### 2. `plan23.yml` — scheduled but never run
**Likely cause:** New workflow file hasn’t had its first scheduled trigger yet, or the cron schedule is in the future / mis‑written.  
**Next step:** Open `plan23.yml`, verify the `on.schedule` cron, then run it manually once to confirm it executes.

---

### 3. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects `..` in artifact paths.  
The subsequent git commit/push actually succeeded (commit created, rebase + push completed), but the workflow fails because the artifact upload step errored.  
**Next step:** Fix the artifact path in the workflow (use an absolute path or a path relative to the workspace root, e.g. `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..` traversal). Re‑run the workflow.

---

### 4. `research/data/plan19` — data stale (last commit 8.7 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Resolve problem #1; the data freshness will recover automatically on the next successful run.

---

**Note:** `plan23.yml` has never run, so its data freshness isn’t tracked yet. No PC‑side issues are visible from the CI logs.
