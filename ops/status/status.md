# Backup AI status

Generated 2026-12-14 19:30 La Paz (2026-12-14T23:30:52Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 3.1 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.0 | 3.0 |
| plan10.yml | manual-only | 741.8 | - |
| plan11.yml | manual-only | 297.6 | - |
| plan15.yml | manual-only | 621.8 | - |
| plan16.yml | manual-only | 612.2 | - |
| plan17.yml | manual-only | 612.2 | - |
| plan18.yml | manual-only | 592.5 | - |
| plan19.yml | ok | 8.0 | 3.0 |
| plan20.yml | manual-only | 290.4 | - |
| plan21.yml | ok | 0.5 | 30.0 |
| plan22.yml | manual-only | 291.5 | - |
| plan23.yml | running | 3.0 | 3.0 |
| plan24.yml | failed | 22.6 | 30.0 |
| plan26.yml | manual-only | 124.9 | - |
| plan27.yml | manual-only | 8.9 | - |
| plan28.yml | ok | 9.0 | 28.4 |
| plan29.yml | manual-only | 124.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 622.9 | - |
| probe19.yml | manual-only | 453.4 | - |
| probe22.yml | manual-only | 297.7 | - |
| probe27.yml | manual-only | 129.8 | - |
| tradebot-scan.yml | ok | 2.3 | 26.5 |
| tradebot-settle.yml | ok | 15.2 | 26.0 |
| trial-scan-backstop.yml | ok | 2.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T23:30:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-14T20:25:21Z | 3.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 294.4 | - |
| research/results | info | 2026-12-14T19:10:08Z | 4.3 | - |
| trial | ok | 2026-12-14T08:16:10Z | 15.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – 2026-12-14T23:30:52Z**

---

### 1. `plan24.yml` workflow – failed run
**Likely cause**  
The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids relative `..` paths in the `path` input, so the upload step errored and marked the job failed. The subsequent commit/push logic actually succeeded after a rebase, but the workflow had already failed.

**Suggested next step**  
Change the `path` value in the workflow to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) so the artifact upload accepts it.

---

### 2. `research/data/plan19` – stale (3.1 h > 3 h limit)
**Likely cause**  
The data directory hasn’t been committed in just over the 3-hour freshness window. This is a minor timing slip, not a pipeline error.

**Suggested next step**  
Trigger the plan19 data-refresh workflow manually (or wait for its next scheduled run) so a new commit lands and resets the age clock.

---

*No other problems detected. The user’s local machine is not visible from here; if the plan19 refresh is normally triggered locally, that may be why it’s slightly overdue.*
