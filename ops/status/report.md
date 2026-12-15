**plan24.yml – failed run**

**Likely cause**  
The `verify-upload` step runs immediately after the artifact upload completes, but GitHub’s artifact service hasn’t yet made the new artifact visible to the API. The upload returns success (artifact ID 16868829010), yet the subsequent verification call gets HTTP 404 “artifact no longer available.” This is a known race condition in GitHub Actions when upload and verification are back-to-back.

**Suggested next step**  
Add a short retry/backoff (e.g., 5–10 seconds with a few retries) in `tools/plan24_persistence.py verify-upload` before it calls the GitHub API, or insert a `sleep` step in the workflow between upload and verification. This is a workflow/tooling fix—nothing on your local machine.
