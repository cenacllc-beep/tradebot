# Backup AI status

Generated 2026-12-10 18:40 La Paz (2026-12-10T22:40:15Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.0 | 3.0 |
| plan10.yml | manual-only | 644.9 | - |
| plan11.yml | manual-only | 200.8 | - |
| plan15.yml | manual-only | 525.0 | - |
| plan16.yml | manual-only | 515.4 | - |
| plan17.yml | manual-only | 515.4 | - |
| plan18.yml | manual-only | 495.7 | - |
| plan19.yml | running | 3.1 | 3.0 |
| plan20.yml | manual-only | 193.6 | - |
| plan21.yml | ok | 1.6 | 30.0 |
| plan22.yml | manual-only | 194.7 | - |
| plan23.yml | running | 4.5 | 3.0 |
| plan24.yml | failed | 22.6 | 30.0 |
| plan26.yml | manual-only | 28.1 | - |
| plan27.yml | running | 2.4 | - |
| plan28.yml | ok | 8.1 | 28.4 |
| plan29.yml | manual-only | 28.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 526.1 | - |
| probe19.yml | manual-only | 356.6 | - |
| probe22.yml | manual-only | 200.9 | - |
| probe27.yml | manual-only | 33.0 | - |
| tradebot-scan.yml | ok | 2.8 | 26.5 |
| tradebot-settle.yml | ok | 14.8 | 26.0 |
| trial-scan-backstop.yml | ok | 3.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T22:39:18Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-10T22:25:20Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 197.6 | - |
| research/results | info | 2026-12-10T20:10:00Z | 2.5 | - |
| trial | ok | 2026-12-10T07:54:13Z | 14.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – 2026-12-10**

**Problem:** `plan24.yml` failed (run 48436742979)

**Likely cause:** The `actions/upload-artifact` step received a path containing `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions rejects artifact paths that use relative `..` traversal. The upload step errored, which caused the workflow to fail even though the later git commit/push/rebase succeeded.

**Suggested next step:** In the workflow file, change the `path` input for `actions/upload-artifact` to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or a workspace-relative path that does not contain `..`. The store directory appears to live one level above the repository checkout, so either:
- Set `PLAN24_STORE` to an absolute path in the job’s `env`, or
- Use `${{ runner.temp }}/plan24_store` (or another allowed location) and copy/move the data there before upload.

**Note:** The git push/rebase logic recovered cleanly; the only blocker is the artifact upload path. No local PC involvement is needed.
