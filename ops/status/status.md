# Backup AI status

Generated 2026-12-06 00:16 La Paz (2026-12-06T04:16:46Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 51.3 h (schedule allows 30.0 h)
- plan23.yml: no run for 4.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.6 | 3.0 |
| plan10.yml | manual-only | 530.5 | - |
| plan11.yml | manual-only | 86.4 | - |
| plan15.yml | manual-only | 410.6 | - |
| plan16.yml | manual-only | 401.0 | - |
| plan17.yml | manual-only | 400.9 | - |
| plan18.yml | manual-only | 381.3 | - |
| plan19.yml | running | 2.6 | 3.0 |
| plan20.yml | manual-only | 79.2 | - |
| plan21.yml | stale | 51.3 | 30.0 |
| plan22.yml | manual-only | 80.3 | - |
| plan23.yml | stale | 4.3 | 3.0 |
| plan24.yml | failed | 10.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 411.7 | - |
| probe19.yml | manual-only | 242.2 | - |
| probe22.yml | manual-only | 86.5 | - |
| tradebot-scan.yml | ok | 3.3 | 26.5 |
| tradebot-settle.yml | ok | 3.7 | 26.0 |
| trial-scan-backstop.yml | ok | 3.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T04:16:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T04:05:27Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 83.2 | - |
| research/results | info | 2026-12-03T14:59:39Z | 61.3 | - |
| trial | ok | 2026-12-06T00:58:45Z | 3.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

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
