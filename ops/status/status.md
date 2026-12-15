# Backup AI status

Generated 2026-12-15 12:27 La Paz (2026-12-15T16:27:22Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.8 | 3.0 |
| plan10.yml | manual-only | 758.7 | - |
| plan11.yml | manual-only | 314.6 | - |
| plan15.yml | manual-only | 638.7 | - |
| plan16.yml | manual-only | 629.1 | - |
| plan17.yml | manual-only | 629.1 | - |
| plan18.yml | manual-only | 609.5 | - |
| plan19.yml | running | 3.9 | 3.0 |
| plan20.yml | manual-only | 307.3 | - |
| plan21.yml | ok | 17.5 | 30.0 |
| plan22.yml | manual-only | 308.5 | - |
| plan23.yml | running | 3.5 | 3.0 |
| plan24.yml | failed | 9.8 | 30.0 |
| plan26.yml | manual-only | 141.8 | - |
| plan27.yml | manual-only | 25.8 | - |
| plan28.yml | running | 0.2 | 28.4 |
| plan29.yml | manual-only | 141.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 639.9 | - |
| probe19.yml | manual-only | 470.3 | - |
| probe22.yml | manual-only | 314.7 | - |
| probe27.yml | manual-only | 146.8 | - |
| tradebot-scan.yml | ok | 19.2 | 26.5 |
| tradebot-settle.yml | ok | 2.0 | 26.0 |
| trial-scan-backstop.yml | ok | 2.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T15:57:20Z | 0.5 | 6 |
| research/data/plan19 | ok | 2026-12-15T16:25:19Z | 0.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 311.3 | - |
| research/results | info | 2026-12-14T19:10:08Z | 21.3 | - |
| trial | ok | 2026-12-15T14:25:17Z | 2.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report: plan24.yml failure**

**Problem:** The workflow uploaded its artifact successfully (3.7 MB, 398 files, artifact ID 16868829010), but the subsequent `verify-upload` step immediately failed with `ArtifactGone: artifact no longer available (HTTP 404)`. The publish step then failed because there was no verified upload receipt.

**Likely cause:** A timing/race condition in GitHub Actions — the artifact upload API returns success, but the artifact isn't yet queryable/verifiable via the API. This is a known intermittent behavior on hosted runners.

**Suggested next step:** Add a short retry/backoff loop in `tools/plan24_persistence.py verify-upload` (e.g., wait 5–10 s, retry up to 3 times) before declaring the artifact gone. No changes to frozen research code, workflows, or secrets are needed.
