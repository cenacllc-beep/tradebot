**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler delay, workflow disabled, or runner queue backlog).  
**Next step:** Open the workflow in the Actions tab, check “Last run” and “Schedule” settings; if it looks correct, manually trigger a run to unblock.

---

### 2. `plan23.yml` — stale (no run for 6.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan19 — scheduler didn’t start the job.  
**Next step:** Same as above: verify schedule in the Actions UI and manually dispatch a run.

---

### 3. `plan24.yml` — failed (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects relative `..` paths.  
The subsequent git commit/push succeeded after a rebase, but the workflow failed because the artifact upload step errored.  
**Next step:** Edit the workflow file (`plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do not change any other logic.

---

### 4. `research/data/plan19` — stale (last commit 5.8 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commits were pushed.  
**Next step:** Fix problem #1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the scheduled workflows are configured to run on self-hosted runners that are offline, that would also explain the staleness. Check runner status in Settings → Actions → Runners if you use self-hosted.
