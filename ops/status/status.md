# Backup AI status

Generated 2026-12-06 03:43 La Paz (2026-12-06T07:43:34Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- live20.yml: no run for 6.1 h (schedule allows 3.0 h)
- plan21.yml: no run for 54.8 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 6.1 | 3.0 |
| plan10.yml | manual-only | 534.0 | - |
| plan11.yml | manual-only | 89.9 | - |
| plan15.yml | manual-only | 414.0 | - |
| plan16.yml | manual-only | 404.4 | - |
| plan17.yml | manual-only | 404.4 | - |
| plan18.yml | manual-only | 384.7 | - |
| plan19.yml | ok | 6.1 | 3.0 |
| plan20.yml | manual-only | 82.6 | - |
| plan21.yml | stale | 54.8 | 30.0 |
| plan22.yml | manual-only | 83.8 | - |
| plan23.yml | ok | 0.3 | 3.0 |
| plan24.yml | failed | 13.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 415.1 | - |
| probe19.yml | manual-only | 245.6 | - |
| probe22.yml | manual-only | 89.9 | - |
| tradebot-scan.yml | ok | 6.8 | 26.5 |
| tradebot-settle.yml | ok | 7.2 | 26.0 |
| trial-scan-backstop.yml | ok | 7.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T07:43:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T07:05:19Z | 0.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 86.6 | - |
| research/results | info | 2026-12-03T14:59:39Z | 64.7 | - |
| trial | ok | 2026-12-06T00:58:45Z | 6.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions (2026-12-06 07:43 UTC)**

---

### 1. `live20.yml` — **stale** (no run for 6.1 h, schedule allows 3.0 h)
**Likely cause:** GitHub’s scheduled workflow dispatcher is delayed or the workflow file has a syntax/trigger issue that prevents it from queuing.  
**Next step:** Open the workflow run list in the Actions tab; if no “Scheduled” run appears, check the YAML for a valid `on.schedule` cron and that the file is on `main`. If the YAML looks correct, it’s a GitHub platform delay — re-run manually once to unblock.

---

### 2. `plan21.yml` — **stale** (no run for 54.8 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler delay or trigger misconfiguration. The longer gap makes a platform hiccup more likely.  
**Next step:** Verify the cron expression in `plan21.yml` and that the file is on `main`. If correct, trigger a manual run (workflow_dispatch) to confirm the workflow itself works; then watch for the next scheduled slot.

---

### 3. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)
**Likely cause:** The artifact upload step uses an invalid path:
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The `actions/upload-artifact` action rejects paths containing `..`. The git push/rebase noise later in the log succeeded, so the failure is the artifact step.  
**Next step:** Edit `plan24.yml` (not a frozen file) and change the `path:` input to an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved via `working-directory`). Re-run the workflow.

---

**Note:** The two stale scheduled workflows (`live20.yml`, `plan21.yml`) run on GitHub’s runners; your local PC is not involved. If manual triggers work but scheduled ones don’t, the issue is on GitHub’s side.
