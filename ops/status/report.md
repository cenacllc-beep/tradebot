**plan24.yml — failed**

**Likely cause**  
The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids relative pathing with `.` or `..`, so the upload failed and the job stopped there.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either—use a path fully inside the workspace or set `PLAN24_STORE` to a workspace-relative directory like `plan24_store` and reference it as `plan24_store`).

---

**Secondary observation (not a blocker)**  
The log shows `download finished; still to fetch: {"market_days": 80, "metar_files": 68}`. This means the data fetch didn’t complete in this run; the workflow is designed to retry later. No action needed unless the backlog keeps growing.

---

**Note**  
The git push initially failed due to a concurrent commit on `main`, but the built-in rebase/retry logic succeeded on the second attempt. That part is working as intended.
