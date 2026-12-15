# Backup AI status

Generated 2026-12-15 15:57 La Paz (2026-12-15T19:57:06Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.5 | 3.0 |
| plan10.yml | manual-only | 762.2 | - |
| plan11.yml | manual-only | 318.1 | - |
| plan15.yml | manual-only | 642.2 | - |
| plan16.yml | manual-only | 632.6 | - |
| plan17.yml | manual-only | 632.6 | - |
| plan18.yml | manual-only | 613.0 | - |
| plan19.yml | ok | 7.3 | 3.0 |
| plan20.yml | manual-only | 310.8 | - |
| plan21.yml | ok | 20.9 | 30.0 |
| plan22.yml | manual-only | 312.0 | - |
| plan23.yml | running | 1.5 | 3.0 |
| plan24.yml | failed | 13.3 | 30.0 |
| plan26.yml | manual-only | 145.3 | - |
| plan27.yml | manual-only | 29.3 | - |
| plan28.yml | ok | 0.3 | 28.4 |
| plan29.yml | manual-only | 145.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 643.4 | - |
| probe19.yml | manual-only | 473.8 | - |
| probe22.yml | manual-only | 318.1 | - |
| probe27.yml | manual-only | 150.2 | - |
| tradebot-scan.yml | ok | 0.1 | 26.5 |
| tradebot-settle.yml | ok | 5.5 | 26.0 |
| trial-scan-backstop.yml | ok | 5.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T19:56:38Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-15T18:05:19Z | 1.9 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 314.8 | - |
| research/results | info | 2026-12-15T16:28:15Z | 3.5 | - |
| trial | ok | 2026-12-15T14:25:17Z | 5.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

**Likely cause**  
The `verify-upload` step runs immediately after the artifact upload completes, but GitHub’s artifact service hasn’t yet made the new artifact visible to the API. The upload returns success (artifact ID 16868829010), yet the subsequent verification call gets HTTP 404 “artifact no longer available.” This is a known race condition in GitHub Actions when upload and verification are back-to-back.

**Suggested next step**  
Add a short retry/backoff (e.g., 5–10 seconds with a few retries) in `tools/plan24_persistence.py verify-upload` before it calls the GitHub API, or insert a `sleep` step in the workflow between upload and verification. This is a workflow/tooling fix—nothing on your local machine.
