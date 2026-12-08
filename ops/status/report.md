**Status Report — plan24.yml (failed)**  

**Problem 1: Artifact upload fails**  
- **Log evidence:** `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
- **Likely cause:** The `actions/upload-artifact` step uses a path containing `..`, which the action rejects.  
- **Next step:** Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or a workspace-relative path without `..`.  

**Problem 2: Git push initially rejected (but later succeeds after rebase)**  
- **Log evidence:** First push fails with `! [rejected] HEAD -> main (fetch first)`; the script then rebases and pushes successfully (`Successfully rebased and updated refs/heads.main` and `37bc034b..dd346923 HEAD -> main`).  
- **Likely cause:** Another workflow or user pushed to `main` between checkout and push. The retry logic handles it, so this is not the cause of the overall failure.  
- **Next step:** No action needed; the rebase/retry logic works.  

**Overall:** The job fails because the artifact-upload step errors out. Fix the artifact path and the workflow should pass.
