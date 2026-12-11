# Backup AI status

Generated 2026-12-11 01:38 La Paz (2026-12-11T05:38:23Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 4.9 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)
- research/data/plan19 last committed 5.2 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.0 | 3.0 |
| plan10.yml | manual-only | 651.9 | - |
| plan11.yml | manual-only | 207.8 | - |
| plan15.yml | manual-only | 531.9 | - |
| plan16.yml | manual-only | 522.3 | - |
| plan17.yml | manual-only | 522.3 | - |
| plan18.yml | manual-only | 502.6 | - |
| plan19.yml | stale | 10.1 | 3.0 |
| plan20.yml | manual-only | 200.5 | - |
| plan21.yml | ok | 8.6 | 30.0 |
| plan22.yml | manual-only | 201.7 | - |
| plan23.yml | running | 2.2 | 3.0 |
| plan24.yml | failed | 3.0 | 30.0 |
| plan26.yml | manual-only | 35.0 | - |
| plan27.yml | running | 4.3 | - |
| plan28.yml | ok | 15.0 | 28.4 |
| plan29.yml | manual-only | 35.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 533.0 | - |
| probe19.yml | manual-only | 363.5 | - |
| probe22.yml | manual-only | 207.8 | - |
| probe27.yml | manual-only | 40.0 | - |
| tradebot-scan.yml | ok | 9.7 | 26.5 |
| tradebot-settle.yml | ok | 21.7 | 26.0 |
| trial-scan-backstop.yml | ok | 10.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-11T05:37:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-11T00:25:19Z | 5.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 204.5 | - |
| research/results | info | 2026-12-11T00:38:56Z | 5.0 | - |
| trial | ok | 2026-12-10T07:54:13Z | 21.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.9 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing. Common reasons: workflow file has a syntax error in the `on.schedule` cron, the workflow is disabled in the Actions UI, or the repository’s Actions permissions block scheduled runs.  
**Next step:** Open the workflow in the Actions tab, confirm it’s enabled, and verify the cron expression (e.g., `0 */3 * * *`). If it looks correct, trigger a manual run to see if it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step fails because the path uses `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions forbids `..` in artifact paths. The git push initially rejected (concurrent update) but succeeded on retry after rebase — that part recovered.  
**Next step:** Change the `path` input to an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` won’t work; use a directory inside the workspace or set `working-directory` appropriately).

---

### 3. `research/data/plan19` — stale (last commit 5.2 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the `plan19` workflow hasn’t run, so no new data commits are produced.  
**Next step:** Fix Problem 1; once `plan19.yml` runs on schedule, it should commit fresh data and clear this staleness.

---

**Note:** I cannot see your local PC. If the `plan19` schedule works in GitHub but you’re testing locally, ensure you’re not relying on a local scheduler that may be down.
