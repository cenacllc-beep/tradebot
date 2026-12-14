# PLAN24 persistence and publication contract

This correction wraps the frozen PLAN24 collector. It changes transport, integrity
checks and publication ordering. It does not change research/plan24.py, its frozen
plan or tests, the dates, statistical rules, data providers, rate limits, download
budget, action pins, artifact names, 90-day retention, daily schedule or concurrency
group. It has no broker operation.

## Store and evidence

PLAN24_STORE is the canonical plan24_store directory under runner.temp. The first
step exports the RUNNER_TEMP path through GITHUB_ENV before any helper or stage;
the runner context is unavailable in job-level env. Both workflow copies are
identical. The plan24-store upload includes hidden files and
treats an absent store as an error. A present signals file also requires a
successful plan24-signals upload. A failed or missing upload never authorizes
repository counts.

Each store contains .plan24-checkpoint.json, which binds:

- Repository and workflow IDs, run and attempt, the triggering head and actual
  checked-out source commit, and the unchanged frozen identity digest.
- Every payload path, byte size and SHA-256, including nested and hidden state.
- Logical completeness from the frozen completeness() function. Archive file count
  is not substituted for the number of collected radar records.
- Stage outcome, complete or partial checkpoint status, counts and their digest,
  and exact repository metadata bytes eligible for publication.
- The signals' original semantic SHA-256, when present. This is the frozen
  canonical hash over SIG_KEYS, separate from gzip bytes or the artifact ZIP hash.

The pinned upload action's hexadecimal artifact-digest must equal the REST API
sha256 digest. The wrapper downloads the produced artifact into a private temporary
directory, verifies the outer ZIP, extracts safely and verifies the inner manifest
and logical counts before publication is admitted. This must actually run at
runtime. Local synthetic fixtures do not establish a real GitHub upload or later
scheduled restoration.

## Restoration and lost-store recovery

The wrapper inventories all pages of this workflow's runs and the repository's
retained artifacts. It admits only completed schedule or workflow_dispatch runs on
main, with the same repository/workflow identity and no pull request provenance.
A failed run can still contain a valid partial checkpoint.

Candidates are tried newest first. Expired, missing, corrupt or unverifiable
artifacts are recorded and an older valid candidate is tried. Authentication,
rate-limit, server, transport and incomplete-pagination errors stop the job.
They never mean no artifact. A valid checkpoint is reused before any collection.

ZIP members must be relative, unambiguous paths without traversal, symlinks, special
files, duplicate/case-colliding names or an extra wrapper directory. Extraction has
size/count limits. It occurs in a private sibling directory; promotion uses an
atomic no-replace rename. An existing or concurrently created destination is
preserved. A partially extracted archive is never promoted or uploaded.

If a complete, successful inventory finds no valid checkpoint, the existing frozen
lost-store recovery remains available. The receipt is RECOVERY_INVENTORIED, with
the historical counts digest and reasons rejected artifacts could not be used.
Counts alone never prove that a recoverable store is lost. This change adds no new
approval flag and does not itself trigger a run.

A valid partial store remains reusable even if signals were committed historically.
Separate signal restoration is attempted only for a verified complete final store,
and must match the committed semantic digest and market scope. If that signal
artifact is unavailable, the collection is preserved. The frozen signals stage can
rebuild its file only with exact semantic equality; the score refuses missing
signals. No signal generation occurs in the persistence helper.

## Stage-specific publication

| Stage | Persistence/publication rule |
|---|---|
| status | No checkpoint or repository publication. |
| freeze | Successful stage and a fresh identity file only. Existing once-only history guard remains. |
| probe | A fresh valid probe receipt and pinned lock may publish. A recorded failed probe is retained despite exit 1, so the existing once-only guard still stops a second probe. A failure before stage start publishes nothing. |
| daily | A successful invocation may publish verified partial counts, including future days or pending METAR. Exit 0 or zero missing files does not mean the season is complete. |
| final | A valid partial checkpoint may be retained. Final publication needs complete logical coverage and the frozen final_pass marker. Budget exit 0 without completion is held. |
| signals | Store and separate signals artifacts must both verify; semantic digest and exact metadata bytes must match. Recovery may retain an already committed SHA record unchanged. |
| score | Store and signals must verify; both fresh JSON and Markdown outputs must be bound to the checkpoint. Failed or partial output is never published. |

A failed daily or final invocation can retain a genuinely changed, valid partial
checkpoint after fresh logical counting. Its counts remain in the artifact only,
its failure remains visible, and it publishes no repository counts or completion
claim. Arbitrary import/validation failures do not become successful checkpoints.
An unfinished temporary write or a new final-pass marker from a failed stage is
not admitted.

Only exact stage-approved paths are staged. Working-tree, index and committed bytes
are checked. Source and metadata snapshots are checked before publication and
before each push. The existing retry can rebase an unrelated upstream update;
a change to PLAN24 metadata, executable source, workflow or frozen/governance input
stops the retry. No broad prefix-based git add can sweep in a late file.

Successful signal/score output text is also retained, with exact hashes, in the
checkpoint manifest. If a verified checkpoint has once-only output absent or
different in the repository, restoration retains the store and stops with
TERMINAL_PUBLICATION_RECOVERY_REQUIRED. Recover those exact reviewed outputs;
do not recompute signals or score to replace a failed publication.

## Acceptance and limits

The new regression suite uses synthetic archives, HTTP responses and stage
receipts. It also exercises the unchanged completeness function on synthetic data,
an adversarial fallback through that real reader, native atomic promotion, and a
temporary local Git repository for exact staging and unrelated rebase. It does not
connect to GitHub, a provider or a broker.

The repair is an isolated candidate until independently reviewed and integrated
under the existing release workflow. No dispatch, collection or push to main is
part of preparing this candidate. Final operational acceptance requires a real
pinned-action upload, a verified runtime receipt and subsequent restoration using
the exact integrated source. Research and trading decisions remain separate.
