"""Transport/checkpoint wrapper for frozen PLAN24. Python 3.8+, standard library.

This module never collects research data, computes signals, scores, or calls a broker.
The only remote operations are GitHub GETs through the runner's existing gh CLI.
The collector's frozen completeness() is reused for logical coverage, never replaced
by a ZIP-member count. All CLI receipts live in RUNNER_TEMP, outside the repository.
"""
import argparse
import ctypes
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
import zipfile
import zlib

MANIFEST = ".plan24-checkpoint.json"
WORKFLOW = ".github/workflows/plan24.yml"
COUNTS = "research/data/plan24/counts.json"
IDENTITY = "research/results/plan24_identity.json"
SIGNAL_RECORD = "research/results/plan24_signals_sha256.json"
PROBE = "research/results/plan24_probe.json"
LOCK = "research/data/plan24/requirements.lock"
PERSISTENCE = "research/data/plan24/persistence.json"
DATA_STAGES = {"daily", "final", "signals", "score"}
SIG_KEYS = ("signals", "lost", "per_market", "no_price", "markets", "fill_back",
            "boundary", "delays", "mrms_version")
COUNT_KEYS = ("market_days_listed", "markets", "files_needed", "files_stored",
              "files_missing", "files_late_over_1h_by_date", "left")
LEFT_KEYS = {"market_days", "listings", "files", "candle_days", "metar_files"}
HEX = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
MAX_JSON = 256 * 1024 * 1024
MAX_ARCHIVE = 4 * 1024 * 1024 * 1024
MAX_MEMBER = 512 * 1024 * 1024
MAX_MEMBERS = 250000


class CheckpointError(RuntimeError):
    pass


class TransportError(CheckpointError):
    pass


class ArtifactGone(CheckpointError):
    """Confirmed unavailable; direct GET errors never establish permanent loss."""


def require(condition, message):
    if not condition:
        raise CheckpointError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def stamp(value):
    require(isinstance(value, str), "invalid timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.tzinfo is not None, "timestamp lacks timezone")
    return parsed


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canon(value).encode("utf-8")).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as stream:
        data = stream.read(MAX_JSON + 1)
    require(len(data) <= MAX_JSON, "JSON exceeds bounded reader")
    # Duplicate keys must not disagree between the manifest and the consumer.
    def pairs(items):
        obj = {}
        for key, value in items:
            require(key not in obj, "duplicate JSON key")
            obj[key] = value
        return obj
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(CheckpointError("nonfinite JSON")))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(canon(value) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, str(path))
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def output(**values):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as stream:
            for key, value in values.items():
                stream.write("%s=%s\n" % (key, str(value).lower() if isinstance(value, bool) else value))


def relative_name(name):
    require(isinstance(name, str) and bool(name), "empty archive path")
    require(not any(c in name for c in ("\\", ":", "\x00", "\n", "\r")), "unsafe archive path")
    require(not name.startswith("/") and "//" not in name, "absolute or ambiguous archive path")
    raw = name[:-1] if name.endswith("/") else name
    parts = raw.split("/")
    require(all(p and p not in (".", "..") and p.rstrip(" .") == p for p in parts), "traversal or ambiguous path")
    reserved = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % n for n in range(1, 10)} | {"LPT%d" % n for n in range(1, 10)}
    require(all(p.split(".")[0].upper() not in reserved for p in parts), "reserved device path")
    return PurePosixPath(*parts)


def safe_extract(archive, destination):
    """Extract into a new private directory, rejecting links, collisions and bombs."""
    require(Path(archive).stat().st_size <= MAX_ARCHIVE, "archive exceeds size limit")
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as zipped:
        infos = zipped.infolist()
        require(0 < len(infos) <= MAX_MEMBERS, "empty or oversized archive")
        require(sum(i.file_size for i in infos) <= MAX_ARCHIVE, "expanded archive exceeds size limit")
        seen, files = set(), set()
        for info in infos:
            name = relative_name(info.filename)
            key = str(name).casefold()
            require(key not in seen, "duplicate or case-colliding archive path")
            seen.add(key)
            mode = stat.S_IFMT(info.external_attr >> 16)
            require(mode in (0, stat.S_IFREG, stat.S_IFDIR), "archive link or special file")
            require(not info.flag_bits & 1, "encrypted archive")
            require(info.file_size <= MAX_MEMBER, "archive member exceeds size limit")
            require(not any(str(p).casefold() in files for p in name.parents if str(p) != "."), "file used as directory")
            if not info.is_dir():
                require(not any(s.startswith(key + "/") for s in seen), "directory replaced by file")
                files.add(key)
        for info in infos:
            target = destination.joinpath(*relative_name(info.filename).parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(info) as source, open(target, "xb") as sink:
                    shutil.copyfileobj(source, sink, 1024 * 1024)


def promote_no_replace(source, target):
    """Atomic directory promotion which cannot overwrite a concurrent winner."""
    source, target = Path(source), Path(target)
    require(source.parent.stat().st_dev == target.parent.stat().st_dev, "promotion crosses filesystem")
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        fn = getattr(libc, "renameat2", None)
        require(fn is not None, "atomic no-replace rename unavailable")
        fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        fn.restype = ctypes.c_int
        if fn(-100, os.fsencode(source), -100, os.fsencode(target), 1):
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err))
    elif os.name == "nt":
        os.rename(str(source), str(target))  # Windows refuses an existing destination.
    else:
        raise CheckpointError("atomic no-replace directory promotion unsupported")


def inventory_files(store):
    store = Path(store)
    require(store.is_dir() and not store.is_symlink(), "store is absent or not a real directory")
    result = {}
    for current, dirs, names in os.walk(str(store), followlinks=False):
        for name in dirs:
            require(not Path(current, name).is_symlink(), "store contains directory symlink")
        for name in names:
            path = Path(current, name)
            rel = path.relative_to(store).as_posix()
            relative_name(rel)
            require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_nlink == 1, "store contains link or special file")
            require(not rel.endswith(".tmp"), "unfinished store write")
            if rel == MANIFEST:
                continue
            result[rel] = {"sha256": file_sha(path), "bytes": path.stat().st_size}
    require(bool(result) and any(n.startswith(("markets/", "listings/", "extracts/", "candles/", "metar/"))
                                or n == "signals.json.gz" for n in result), "empty research store")
    return result


def validate_payload(store):
    """Only structure/coverage is inspected. No extract value is logged or scored."""
    store = Path(store)
    files = inventory_files(store)
    for name in files:
        path = store / name
        top = name.split("/")[0]
        require(top in {"markets", "listings", "extracts", "candles", "metar", "state.json", "signals.json.gz"}
                or top.startswith("."), "unexpected store root or wrapper directory")
        if top in ("markets", "listings", "extracts", "candles", "metar"):
            require(name.endswith(".json.gz"), "unexpected research payload file")
            record = read_json(path)
            require(isinstance(record, dict), "invalid research payload object")
            field = "markets" if top in ("markets", "candles") else "files" if top in ("listings", "extracts") else "rows"
            if top == "metar" and "error" in record:
                continue  # Frozen final-pass missing-data sentinel.
            typ = list if top in ("markets", "metar") else dict
            require(isinstance(record.get(field), typ), "invalid research payload collection")
    state = read_json(store / "state.json") if (store / "state.json").exists() else {}
    require(isinstance(state, dict), "invalid collector state")
    return files, state


def count_projection(counts):
    require(isinstance(counts, dict) and all(k in counts for k in COUNT_KEYS), "missing logical counts")
    for key in COUNT_KEYS[:5]:
        require(type(counts[key]) is int and counts[key] >= 0, "invalid logical count")
    left = counts["left"]
    require(isinstance(left, dict) and set(left) == LEFT_KEYS, "invalid remaining counts")
    require(all(type(v) is int and v >= 0 for v in left.values()), "invalid remaining count")
    require(counts["files_missing"] <= counts["files_stored"] <= counts["files_needed"], "inconsistent file counts")
    require(left["files"] == counts["files_needed"] - counts["files_stored"], "inconsistent remaining files")
    require(isinstance(counts["files_late_over_1h_by_date"], dict), "invalid coverage metadata")
    return {k: counts[k] for k in COUNT_KEYS}


def frozen_identity(root):
    root = Path(root)
    record = read_json(root / IDENTITY)
    require(isinstance(record, dict) and isinstance(record.get("identity"), dict), "invalid frozen identity")
    pins = {k[5:]: v for k, v in record["identity"].items() if k.startswith("file:")}
    require(set(pins) == {"research/PLAN24.md", "research/plan24.py", "research/plan11.py", "research/plan15.py"},
            "unexpected frozen file identity")
    for name, expected in pins.items():
        require(HEX.fullmatch(str(expected)) is not None and file_sha(root / name) == expected, "frozen source differs: " + name)
    return file_sha(root / IDENTITY)


def collector_counts(store, root):
    """Reuse the unchanged frozen function; imports and computation make no requests."""
    root = Path(root).resolve()
    old_store, old_bytecode = os.environ.get("PLAN24_STORE"), sys.dont_write_bytecode
    os.environ["PLAN24_STORE"], sys.dont_write_bytecode = str(store), True
    try:
        spec = importlib.util.spec_from_file_location("_plan24_checkpoint_counts", str(root / "research/plan24.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.completeness()
    finally:
        sys.dont_write_bytecode = old_bytecode
        if old_store is None:
            os.environ.pop("PLAN24_STORE", None)
        else:
            os.environ["PLAN24_STORE"] = old_store


def check_signals(store, root, required=False, expected_record=None):
    path = Path(store) / "signals.json.gz"
    if not path.exists():
        require(not required, "expected signals file is missing")
        return None
    record = read_json(path)
    committed = expected_record if expected_record is not None else read_json(Path(root) / SIGNAL_RECORD)
    require(isinstance(record, dict) and all(k in record for k in SIG_KEYS), "signals schema differs")
    actual = digest({k: record[k] for k in SIG_KEYS})
    require(record.get("sha256") == actual == committed.get("sha256"), "signals semantic SHA-256 mismatch")
    return actual


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, text=True, timeout=60)
    require(result.returncode == 0, "git inspection failed")
    return result.stdout.rstrip("\r\n")


def ancestor(root, earlier, later):
    require(COMMIT.fullmatch(str(earlier)) and COMMIT.fullmatch(str(later)), "invalid commit provenance")
    result = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", earlier, later],
                            capture_output=True, timeout=60)
    require(result.returncode in (0, 1), "git ancestry unavailable")
    return result.returncode == 0


class GitHub:
    """Only repository-scoped GETs; never logs tokens or signed redirect URLs."""
    def __init__(self, repository):
        require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository), "invalid repository")
        self.prefix = "repos/" + repository + "/"

    # Artifact metadata and ZIP endpoints can be temporarily inaccessible, even
    # after upload succeeds. Only retry failed read-only calls, never collection.
    ARTIFACT_RETRY_DELAYS = (1, 3, 7, 15, 30)
    ARTIFACT_RETRY_CODES = {"404", "410", "429", "500", "502", "503", "504"}

    def request(self, suffix, destination=None, artifact=False):
        require(suffix.startswith(("actions/workflows/", "actions/runs/", "actions/artifacts")), "unsupported API path")
        command = ["gh", "api", "--method", "GET", self.prefix + suffix]
        delays = self.ARTIFACT_RETRY_DELAYS if artifact else ()
        for attempt in range(len(delays) + 1):
            created, complete = False, False
            try:
                try:
                    if destination:
                        with open(destination, "xb") as sink:
                            created = True
                            result = subprocess.run(command, stdout=sink, stderr=subprocess.PIPE, timeout=300)
                    else:
                        result = subprocess.run(command, capture_output=True, timeout=60)
                except (OSError, subprocess.TimeoutExpired) as error:
                    raise TransportError("GitHub transport unavailable: " + type(error).__name__)
                if result.returncode:
                    error = result.stderr.decode("utf-8", "replace")
                    code = re.search(r"HTTP (\d{3})", error)
                    status = code.group(1) if code else "unknown"
                    if artifact and status in self.ARTIFACT_RETRY_CODES and attempt < len(delays):
                        # Clean up the failed attempt before opening the same exclusive
                        # destination again. Never remove a pre-existing file.
                        pass
                    else:
                        # An ambiguous artifact GET is not evidence of permanent loss.
                        # Only the complete inventory/expiry checks may exclude it.
                        raise TransportError("GitHub GET failed (HTTP %s) after %d attempt(s)" % (status, attempt + 1))
                elif destination:
                    require(Path(destination).stat().st_size <= MAX_ARCHIVE, "download exceeds archive limit")
                    complete = True
                    return None
                else:
                    try:
                        return json.loads(result.stdout.decode("utf-8"))
                    except (ValueError, UnicodeError):
                        raise TransportError("GitHub returned invalid JSON")
            finally:
                if created and not complete:
                    try:
                        Path(destination).unlink()
                    except OSError as error:
                        raise TransportError("failed artifact download cleanup: " + type(error).__name__)
            time.sleep(delays[attempt])

    def pages(self, endpoint, key):
        rows, seen, expected = [], set(), None
        for page in range(1, 1001):
            record = self.request(endpoint + ("&" if "?" in endpoint else "?") + "per_page=100&page=%d" % page)
            require(isinstance(record, dict) and type(record.get("total_count")) is int, "incomplete API inventory")
            if expected is None:
                expected = record["total_count"]
            require(record["total_count"] == expected, "inventory changed while paginating; retry read-only")
            batch = record.get(key)
            require(isinstance(batch, list), "invalid API inventory page")
            for row in batch:
                require(isinstance(row, dict) and type(row.get("id")) is int and row["id"] not in seen,
                        "duplicate or invalid inventory ID")
                seen.add(row["id"])
                rows.append(row)
            if len(batch) < 100:
                require(len(rows) == expected, "API inventory is truncated")
                return rows
        raise TransportError("API inventory exceeds pagination bound")


def trusted_run(run, context, completed=True):
    return (isinstance(run, dict) and run.get("workflow_id") == context["workflow_id"]
            and run.get("path") == WORKFLOW and run.get("head_branch") == "main"
            and run.get("event") in ("schedule", "workflow_dispatch") and not run.get("pull_requests")
            and (run.get("repository") or {}).get("id") == context["repository_id"]
            and (run.get("head_repository") or {}).get("id") == context["repository_id"]
            and (not completed or run.get("status") == "completed")
            and COMMIT.fullmatch(str(run.get("head_sha"))) is not None)


def artifact_matches(artifact, run, name, context):
    arun = artifact.get("workflow_run") or {}
    return (artifact.get("name") == name and artifact.get("expired") is False
            and isinstance(artifact.get("expires_at"), str) and stamp(artifact["expires_at"]) > datetime.now(timezone.utc)
            and type(artifact.get("size_in_bytes")) is int and artifact["size_in_bytes"] > 0
            and arun.get("id") == run["id"] and arun.get("repository_id") == context["repository_id"]
            and arun.get("head_repository_id") == context["repository_id"] and arun.get("head_branch") == "main"
            and arun.get("head_sha") == run["head_sha"])


def execution_context(root, client):
    repository = os.environ["GITHUB_REPOSITORY"]
    workflow = client.request("actions/workflows/plan24.yml")
    run_id = int(os.environ["GITHUB_RUN_ID"])
    run = client.request("actions/runs/%d" % run_id)
    context = {"repository": repository, "repository_id": int(os.environ["GITHUB_REPOSITORY_ID"]),
               "workflow_id": workflow["id"], "workflow_path": WORKFLOW, "run_id": run_id,
               "run_attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]), "run_head_sha": run["head_sha"],
               "source_sha": git(root, "rev-parse", "HEAD")}
    require(workflow.get("path") == WORKFLOW and trusted_run(run, context, completed=False), "untrusted current workflow run")
    require(ancestor(root, context["run_head_sha"], context["source_sha"]), "checkout is outside triggering main ancestry")
    return context


def metadata_snapshot(root):
    root = Path(root)
    files = list((root / "research/results").glob("plan24*"))
    data = root / "research/data/plan24"
    if data.exists():
        files += list(data.rglob("*"))
    return {p.relative_to(root).as_posix(): file_sha(p) for p in files if p.is_file()}


def source_snapshot(root):
    """Bind executable source, the workflow, frozen plan and governance, not results."""
    root = Path(root)
    paths = [p for p in root.rglob("*.py") if ".git" not in p.parts and "__pycache__" not in p.parts]
    paths += [root / p for p in (WORKFLOW, "cloud/workflows/plan24.yml", "research/PLAN24.md", "CLAUDE.md")]
    return {p.relative_to(root).as_posix(): file_sha(p) for p in paths if p.is_file()}


def stage_paths(stage):
    return {"freeze": {IDENTITY}, "probe": {PROBE, LOCK}, "daily": {COUNTS}, "final": {COUNTS},
            "signals": {SIGNAL_RECORD}, "score": {"research/results/plan24_result.json", "research/results/plan24_result.md"}}[stage]


def produced_metadata(root, start):
    before, current = start["metadata_before"], metadata_snapshot(root)
    changed = {k for k in set(before) | set(current) if before.get(k) != current.get(k)}
    require(changed <= stage_paths(start["stage"]), "stage changed unrelated PLAN24 metadata")
    require(all(k in current for k in changed), "stage deleted metadata")
    return {k: current[k] for k in sorted(changed)}


def begin(root, store, stage, context, receipt):
    require(stage in DATA_STAGES | {"freeze", "probe", "status"}, "unknown stage")
    require(not Path(receipt).exists(), "stage receipt already exists")
    record = {"schema": 1, "stage": stage, "context": context, "prepared_at": now(),
              "metadata_before": metadata_snapshot(root), "source_before": source_snapshot(root), "started_at": None}
    if stage != "freeze":
        record["identity_sha256"] = frozen_identity(root)
    if stage in DATA_STAGES:
        # Empty bootstrap/recovery is represented by the preceding restore receipt.
        record["files_before"] = inventory_files(store) if any(Path(store).iterdir()) else {}
        state = Path(store) / "state.json"
        record["final_pass_before"] = read_json(state).get("final_pass") if state.exists() else None
    write_json(receipt, record)


def mark_started(receipt):
    record = read_json(receipt)
    require(record.get("started_at") is None, "stage already started")
    record["started_at"] = now()
    write_json(receipt, record)
    output(started=True)


def seal(root, store, start, outcome, counts_reader=collector_counts):
    require(start.get("started_at") and start["stage"] in DATA_STAGES, "data stage did not start")
    stage = start["stage"]
    require(outcome in ("success", "failure"), "unknown/cancelled stage cannot checkpoint")
    require(outcome == "success" or stage in ("daily", "final"), "failed once-only stage cannot checkpoint")
    require(frozen_identity(root) == start["identity_sha256"], "source changed during stage")
    if "source_before" in start:
        require(source_snapshot(root) == start["source_before"], "execution source changed during stage")
    files, state = validate_payload(store)
    actual = count_projection(counts_reader(store, root))
    if outcome == "success":
        counts = read_json(Path(root) / COUNTS)
        require(count_projection(counts) == actual, "published counts differ from stored coverage")
        if stage in ("daily", "final"):
            require(stamp(counts.get("counted")) >= stamp(start["started_at"]), "stale collection counts")
            require(counts.get("failed_this_run", {}) == state.get("failed_this_run", {}), "counts/state failure accounting differs")
    else:
        require(files != start.get("files_before"), "failed stage produced no new partial checkpoint")
        require(state.get("final_pass") == start.get("final_pass_before"), "failed stage changed final-pass authority")
        counts = dict(actual, counted=now(), checkpoint_only=True)
    final = bool(state.get("final_pass")) and not any(actual["left"].values())
    signals = check_signals(store, root, required=stage in ("signals", "score"))
    if signals:
        require(final, "signals cannot accompany an incomplete collection")
    publication_files = produced_metadata(root, start) if outcome == "success" else {}
    if stage == "score" and outcome == "success":
        require(set(publication_files) == stage_paths("score")
                and not (set(start["metadata_before"]) & stage_paths("score")),
                "successful score lacks a fresh complete result pair")
    terminal_outputs = {}
    if stage in ("signals", "score") and outcome == "success":
        for name in publication_files:
            path = Path(root) / name
            require(path.stat().st_size <= 5 * 1024 * 1024, "terminal metadata exceeds repository limit")
            terminal_outputs[name] = path.read_bytes().decode("utf-8")
    manifest = {"schema": 1, "context": start["context"], "identity_sha256": start["identity_sha256"],
                "stage": stage, "stage_outcome": outcome, "sealed_at": now(),
                "checkpoint_status": "complete" if final and outcome == "success" else "partial",
                "collection_complete": final and outcome == "success", "files": files,
                "counts": counts, "counts_sha256": digest(counts), "signals_sha256": signals,
                "publication_files": publication_files, "terminal_outputs": terminal_outputs,
                "repository_counts_sha256": file_sha(Path(root) / COUNTS) if outcome == "success" else None}
    write_json(Path(store) / MANIFEST, manifest)
    output(ready=True, signals_required=signals is not None, checkpoint_status=manifest["checkpoint_status"])
    return manifest


def verify_store(store, root, run, context, counts_reader=collector_counts, is_ancestor=ancestor):
    manifest = read_json(Path(store) / MANIFEST)
    require(isinstance(manifest, dict) and manifest.get("schema") == 1, "missing/unknown checkpoint manifest")
    bound = manifest.get("context") or {}
    for key in ("repository", "repository_id", "workflow_id", "workflow_path"):
        require(bound.get(key) == context[key], "checkpoint provenance mismatch: " + key)
    require(bound.get("run_id") == run["id"] and bound.get("run_head_sha") == run["head_sha"], "checkpoint belongs to a different run")
    require(type(bound.get("run_attempt")) is int and 0 < bound["run_attempt"] <= run.get("run_attempt", 1), "invalid run attempt")
    require(is_ancestor(root, bound["run_head_sha"], bound.get("source_sha")), "checkpoint source is outside run ancestry")
    require(is_ancestor(root, bound["source_sha"], context["source_sha"]), "checkpoint source is not on current main ancestry")
    require(manifest.get("identity_sha256") == frozen_identity(root), "checkpoint frozen identity differs")
    require(manifest.get("stage") in DATA_STAGES and manifest.get("stage_outcome") in ("success", "failure"), "invalid checkpoint stage")
    published = manifest.get("publication_files")
    terminal = manifest.get("terminal_outputs")
    require(isinstance(published, dict) and set(published) <= stage_paths(manifest["stage"]), "invalid checkpoint publication paths")
    require(all(isinstance(v, str) and HEX.fullmatch(v) for v in published.values()), "invalid publication checksum")
    require(isinstance(terminal, dict) and set(terminal) <= set(published), "invalid terminal recovery record")
    require(not terminal or manifest["stage"] in ("signals", "score"), "unexpected terminal recovery stage")
    if manifest["stage"] in ("signals", "score") and manifest["stage_outcome"] == "success":
        require(set(terminal) == set(published), "terminal recovery coverage differs from published outputs")
    if manifest["stage"] == "score":
        require(manifest["stage_outcome"] == "success" and set(published) == stage_paths("score"),
                "score checkpoint lacks complete terminal outputs")
    for name, body in terminal.items():
        require(isinstance(body, str) and len(body.encode("utf-8")) <= 5 * 1024 * 1024
                and hashlib.sha256(body.encode("utf-8")).hexdigest() == published[name], "terminal metadata checksum mismatch")
    files, state = validate_payload(store)
    require(files == manifest.get("files"), "checkpoint file checksum/size/set mismatch")
    counts = manifest.get("counts")
    require(digest(counts) == manifest.get("counts_sha256"), "checkpoint counts digest mismatch")
    try:
        actual_counts = count_projection(counts_reader(store, root))
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as error:
        raise CheckpointError("malformed checkpoint coverage: " + type(error).__name__)
    require(actual_counts == count_projection(counts), "checkpoint logical counts mismatch")
    complete = bool(state.get("final_pass")) and not any(counts["left"].values()) and manifest["stage_outcome"] == "success"
    require(manifest.get("collection_complete") is complete, "checkpoint completion claim differs")
    require(manifest.get("checkpoint_status") == ("complete" if complete else "partial"), "checkpoint status differs")
    signal_identity = None
    if not (Path(root) / SIGNAL_RECORD).exists() and SIGNAL_RECORD in terminal:
        signal_identity = json.loads(terminal[SIGNAL_RECORD])
    signals = check_signals(store, root, required=manifest.get("signals_sha256") is not None, expected_record=signal_identity)
    require(signals == manifest.get("signals_sha256"), "checkpoint signals digest mismatch")
    require(not signals or complete, "signals checkpoint is incomplete")
    return manifest


def download_checked(client, artifact, path):
    expected = artifact.get("digest")
    require(isinstance(expected, str) and expected.startswith("sha256:") and HEX.fullmatch(expected[7:]), "artifact lacks verified SHA-256")
    client.request("actions/artifacts/%d/zip" % artifact["id"], destination=path, artifact=True)
    require(file_sha(path) == expected[7:], "artifact ZIP SHA-256 mismatch")


def select_inventory(client, context):
    runs = client.pages("actions/workflows/plan24.yml/runs", "workflow_runs")
    artifacts = client.pages("actions/artifacts", "artifacts")
    eligible = {r["id"]: r for r in runs if r["id"] != context["run_id"] and trusted_run(r, context)}
    matched = [a for a in artifacts if a.get("name") in ("plan24-store", "plan24-signals")]
    matched.sort(key=lambda a: (stamp(a["created_at"]), a["id"]), reverse=True)
    return eligible, matched, {"schema": 1, "checked_at": now(), "context": context,
                              "workflow_runs_inventoried": len(runs), "repository_artifacts_inventoried": len(artifacts),
                              "artifacts": [{k: a.get(k) for k in ("id", "name", "expired", "created_at", "expires_at", "digest", "size_in_bytes", "workflow_run")} for a in matched],
                              "attempts": [], "status": "INVENTORIED"}


def restore(root, target, client, context, receipt, counts_reader=collector_counts, is_ancestor=ancestor):
    target = Path(target)
    require(not target.exists() and not target.is_symlink(), "restore target already exists; preserve current state")
    frozen_identity(root)  # A local identity failure is fatal, not a corrupt artifact fallback.
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = target.with_name(target.name + ".restore-lock")
    lock.mkdir()  # fail rather than compete with another restore
    report = {"status": "FAILED", "context": context}
    try:
        runs, artifacts, report = select_inventory(client, context)
        for artifact in artifacts:
            run = runs.get((artifact.get("workflow_run") or {}).get("id"))
            if not run or not artifact_matches(artifact, run, "plan24-store", context):
                continue
            attempt = {"id": artifact["id"], "status": "REJECTED"}
            report["attempts"].append(attempt)
            try:
                with tempfile.TemporaryDirectory(prefix=".plan24-restore-", dir=str(target.parent)) as temporary:
                    archive, unpacked = Path(temporary) / "store.zip", Path(temporary) / "store"
                    download_checked(client, artifact, archive)
                    safe_extract(archive, unpacked)
                    manifest = verify_store(unpacked, root, run, context, counts_reader, is_ancestor)
                    terminal_pending = {name: manifest["publication_files"][name]
                                        for name in manifest["terminal_outputs"]
                                        if not (Path(root) / name).exists()
                                        or file_sha(Path(root) / name) != manifest["publication_files"][name]}
                    # A separately retained signals archive can repair a missing file only
                    # after a fully verified, final collection has been restored.
                    signal_record = Path(root) / SIGNAL_RECORD
                    if signal_record.exists() and not (unpacked / "signals.json.gz").exists():
                        if manifest["collection_complete"]:
                            restored = restore_signals(unpacked, root, client, context, runs, artifacts, report, temporary)
                            report["signals_restore_status"] = "RESTORED" if restored else "MISSING_VERIFIED_SIGNALS"
                        else:
                            report["signals_restore_status"] = "PARTIAL_COLLECTION_PRESERVED"
                    report.update(status="TERMINAL_PUBLICATION_RECOVERY_REQUIRED" if terminal_pending else "RESTORED",
                                  terminal_publication_pending=terminal_pending,
                                  artifact_id=artifact["id"], artifact_digest=artifact["digest"],
                                  checkpoint_status=manifest["checkpoint_status"], logical_counts=count_projection(manifest["counts"]),
                                  payload=inventory_files(unpacked))
                    promote_no_replace(unpacked, target)
                    attempt["status"] = "ACCEPTED"
                    return report
            except TransportError as error:
                attempt["status"] = "ACCESS_UNVERIFIED"
                attempt["reason"] = str(error)[:240]
                report["status"] = "ARTIFACT_ACCESS_UNVERIFIED"
                raise  # API failure must not be interpreted as no artifact.
            except (CheckpointError, OSError, ValueError, zipfile.BadZipFile, EOFError, zlib.error,
                    KeyError, TypeError, AttributeError, IndexError) as error:
                attempt["reason"] = str(error)[:240]
                if target.exists():
                    raise CheckpointError("restore destination appeared; preserving concurrent state")
        historical = Path(root) / COUNTS
        if historical.exists():
            report["historical_counts_sha256"] = file_sha(historical)
        with tempfile.TemporaryDirectory(prefix=".plan24-empty-", dir=str(target.parent)) as temporary:
            empty = Path(temporary) / "store"
            empty.mkdir()
            promote_no_replace(empty, target)
        report.update(status="RECOVERY_INVENTORIED" if historical.exists() else "FIRST_COLLECTION", payload={},
                      recovery_reason="complete inventory found no valid store; frozen daily recovery remains unchanged")
        return report
    finally:
        write_json(receipt, report)
        lock.rmdir()


def restore_signals(store, root, client, context, runs, artifacts, report, temporary):
    for artifact in artifacts:
        run = runs.get((artifact.get("workflow_run") or {}).get("id"))
        if not run or not artifact_matches(artifact, run, "plan24-signals", context):
            continue
        attempt = {"id": artifact["id"], "kind": "signals", "status": "REJECTED"}
        report["attempts"].append(attempt)
        try:
            directory = Path(temporary) / ("signals-%d" % artifact["id"])
            archive = directory.with_suffix(".zip")
            download_checked(client, artifact, archive)
            safe_extract(archive, directory)
            require(set(inventory_plain(directory)) == {"signals.json.gz"}, "signals archive has unexpected members")
            check_signals(directory, root, required=True)
            signals = read_json(directory / "signals.json.gz")
            market_ids = set()
            for path in (Path(store) / "markets").glob("*.json.gz"):
                market_ids.update(m["ticker"] for m in read_json(path)["markets"])
            require(set(signals["per_market"]) == market_ids and signals["markets"] == len(market_ids), "signals market scope differs")
            os.rename(directory / "signals.json.gz", Path(store) / "signals.json.gz")
            attempt["status"] = "ACCEPTED"
            return True
        except TransportError as error:
            attempt["status"] = "ACCESS_UNVERIFIED"
            attempt["reason"] = str(error)[:240]
            raise
        except (CheckpointError, OSError, ValueError, zipfile.BadZipFile, EOFError, zlib.error,
                KeyError, TypeError, AttributeError, IndexError) as error:
            attempt["reason"] = str(error)[:240]
    # A verified collection remains useful. The unchanged signals stage can rebuild
    # its file only if it reproduces the committed semantic digest; score refuses
    # missing signals. Do not discard valid coverage or recollect it unnecessarily.
    return False


def inventory_plain(directory):
    return {p.relative_to(directory).as_posix(): file_sha(p) for p in Path(directory).rglob("*") if p.is_file()}


def verify_upload(root, store, client, context, store_id, store_digest, signals_id=None, signals_digest=None,
                  counts_reader=collector_counts, is_ancestor=ancestor):
    require(str(store_id).isdigit() and int(store_id) > 0 and HEX.fullmatch(str(store_digest)), "upload action did not return a valid store ID/digest")
    run = client.request("actions/runs/%d" % context["run_id"])
    require(trusted_run(run, context, completed=False), "upload run provenance differs")
    local = read_json(Path(store) / MANIFEST)
    require(local["context"] == context, "local manifest belongs to a different execution")
    with tempfile.TemporaryDirectory(prefix=".plan24-upload-verify-", dir=str(Path(store).parent)) as temporary:
        artifact = client.request("actions/artifacts/%d" % int(store_id), artifact=True)
        require(artifact_matches(artifact, run, "plan24-store", context), "uploaded store metadata differs")
        require(artifact.get("digest") == "sha256:" + store_digest, "upload action/API digest differs")
        archive, unpacked = Path(temporary) / "store.zip", Path(temporary) / "store"
        download_checked(client, artifact, archive)
        safe_extract(archive, unpacked)
        uploaded = verify_store(unpacked, root, run, context, counts_reader, is_ancestor)
        require(uploaded == local and inventory_files(store) == local["files"], "uploaded checkpoint differs from current store")
        signal_proof = None
        if local["signals_sha256"] is not None:
            require(str(signals_id).isdigit() and int(signals_id) > 0 and HEX.fullmatch(str(signals_digest)), "expected signals upload missing")
            signal_artifact = client.request("actions/artifacts/%d" % int(signals_id), artifact=True)
            require(artifact_matches(signal_artifact, run, "plan24-signals", context), "uploaded signals metadata differs")
            require(signal_artifact.get("digest") == "sha256:" + signals_digest, "signals upload action/API digest differs")
            archive, unpacked = Path(temporary) / "signals.zip", Path(temporary) / "signals"
            download_checked(client, signal_artifact, archive)
            safe_extract(archive, unpacked)
            require(set(inventory_plain(unpacked)) == {"signals.json.gz"}, "signals archive has unexpected members")
            require(check_signals(unpacked, root, True) == local["signals_sha256"], "uploaded signals semantic digest differs")
            require(file_sha(unpacked / "signals.json.gz") == local["files"]["signals.json.gz"]["sha256"], "uploaded signals bytes differ")
            signal_proof = {"artifact_id": int(signals_id), "zip_sha256": signals_digest}
        return {"schema": 1, "status": "VERIFIED_UPLOAD", "verified_at": now(), "context": context,
                "manifest_sha256": file_sha(Path(store) / MANIFEST), "store_artifact_id": int(store_id),
                "store_zip_sha256": store_digest, "signals": signal_proof, "manifest": local}


def authorize_publication(root, store, start, outcome, proof=None):
    root = Path(root)
    stage = start["stage"]
    require(start.get("started_at") and outcome in ("success", "failure"), "stage did not execute")
    before, current = start["metadata_before"], metadata_snapshot(root)
    changed = {k for k in set(before) | set(current) if before.get(k) != current.get(k)}
    allowed = stage_paths(stage)
    require(changed <= allowed, "stage changed unrelated PLAN24 metadata")
    if stage == "freeze":
        require(outcome == "success" and IDENTITY not in before and IDENTITY in changed, "freeze did not create a fresh identity")
        frozen_identity(root)
    elif stage == "probe":
        require(PROBE not in before and PROBE in changed and (root / LOCK).is_file(), "probe did not create a fresh receipt/lock")
        require(frozen_identity(root) == start["identity_sha256"], "probe changed frozen source")
        probe = read_json(root / PROBE)
        require(probe.get("plan") == "research/PLAN24.md" and type(probe.get("passed")) is bool
                and isinstance(probe.get("problems"), list) and stamp(probe.get("probed")) >= stamp(start["started_at"]), "invalid probe receipt")
        require(probe["passed"] == (outcome == "success") and probe["passed"] == (not probe["problems"]), "probe outcome differs")
        require({"numpy==2.3.4", "eccodes==2.50.0", "eccodeslib==2.50.0.33"} <= set((root / LOCK).read_text().splitlines()), "probe lock is not pinned")
    else:
        require(outcome == "success", "failed collection may retain a partial artifact, never repository counts/results")
        require(isinstance(proof, dict) and proof.get("status") == "VERIFIED_UPLOAD", "no verified upload receipt")
        require(proof.get("context") == start["context"], "upload receipt belongs to another execution")
        manifest = proof["manifest"]
        require(manifest == read_json(Path(store) / MANIFEST) and file_sha(Path(store) / MANIFEST) == proof["manifest_sha256"], "store changed after verified upload")
        require(manifest["stage"] == stage and manifest["stage_outcome"] == outcome, "uploaded checkpoint stage differs")
        require(manifest.get("publication_files") == produced_metadata(root, start), "stage output bytes changed after sealing")
        require(inventory_files(store) == manifest["files"] and frozen_identity(root) == start["identity_sha256"], "source/store changed after upload")
        require(file_sha(root / COUNTS) == manifest["repository_counts_sha256"], "counts changed after verified upload")
        if stage != "daily":
            require(manifest["collection_complete"], "partial final checkpoint retained; stage completion is withheld")
        if stage == "signals":
            require(check_signals(store, root, True) == manifest["signals_sha256"] and proof.get("signals"), "expected signals persistence missing")
        if stage == "score":
            require(changed == allowed and not (set(before) & allowed) and proof.get("signals"), "score outputs are not fresh or signals are unverified")
        publication = {k: v for k, v in proof.items() if k != "manifest"}
        publication.update({
            "stage": stage, "checkpoint_status": manifest["checkpoint_status"],
            "collection_complete": manifest["collection_complete"], "counts_sha256": manifest["repository_counts_sha256"]})
        write_json(root / PERSISTENCE, publication)
    final_metadata = metadata_snapshot(root)
    publish_files = {k: v for k, v in final_metadata.items() if before.get(k) != v}
    require(all((root / k).stat().st_size <= 5 * 1024 * 1024 for k in publish_files),
            "publication file exceeds the existing 5 MB repository limit")
    output(allowed=True)
    return {"schema": 1, "context": start["context"], "source_before": start.get("source_before", source_snapshot(root)),
            "metadata_after": final_metadata,
            "files": publish_files}


def check_publication(root, receipt, phase):
    """Stage exact approved bytes and reject source/output drift across an unrelated rebase."""
    root = Path(root)
    require(source_snapshot(root) == receipt["source_before"], "publication source changed")
    require(metadata_snapshot(root) == receipt["metadata_after"], "publication metadata changed")
    expected = receipt["files"]
    require(bool(expected), "no publication files")
    require(all(file_sha(root / p) == sha for p, sha in expected.items()), "publication file changed")
    if phase == "stage-git":
        require(git(root, "rev-parse", "HEAD") == receipt["context"]["source_sha"], "checkout changed before staging")
        state = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
        for entry in state.split("\0"):
            if entry:
                require(entry[:2].strip() not in ("R", "C") and entry[3:] in expected, "unrelated Git changes before publication")
        git(root, "add", "-A", "-f", "--", *sorted(expected))
        selected = set(filter(None, git(root, "diff", "--cached", "--name-only", "-z").split("\0")))
        require(selected == set(expected), "staged publication paths differ")
        for path, sha in expected.items():
            blob = subprocess.run(["git", "-C", str(root), "show", ":" + path], capture_output=True, timeout=60)
            require(blob.returncode == 0 and hashlib.sha256(blob.stdout).hexdigest() == sha, "staged publication bytes differ")
    elif phase == "check-rebase":
        changed = set(filter(None, git(root, "diff", "--name-only", receipt["context"]["source_sha"], "origin/main").splitlines()))
        require(not any(p in receipt["source_before"] or p.endswith(".py") or p.startswith(("research/results/plan24", "research/data/plan24/"))
                        for p in changed), "concurrent main update changes PLAN24 source or publication")
    else:
        require(ancestor(root, receipt["context"]["source_sha"], git(root, "rev-parse", "HEAD")), "publication left main ancestry")
        changed = set(filter(None, git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", "HEAD").split("\0")))
        require(changed == set(expected), "publication commit paths differ")
        for path, sha in expected.items():
            blob = subprocess.run(["git", "-C", str(root), "show", "HEAD:" + path], capture_output=True, timeout=60)
            require(blob.returncode == 0 and hashlib.sha256(blob.stdout).hexdigest() == sha, "publication commit bytes differ")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("restore", "begin", "start", "seal", "verify-upload", "publish",
                                            "stage-git", "check-rebase", "check-commit"))
    parser.add_argument("--root", default=".")
    parser.add_argument("--store", default=os.environ.get("PLAN24_STORE"))
    parser.add_argument("--stage", default=os.environ.get("STAGE"))
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--outcome", default="success")
    parser.add_argument("--proof")
    parser.add_argument("--publication")
    args = parser.parse_args(argv)
    root, store = Path(args.root).resolve(), Path(args.store).absolute() if args.store else None
    require(store is not None and ".." not in store.parts, "canonical store path is required")
    if args.command == "restore":
        client = GitHub(os.environ["GITHUB_REPOSITORY"])
        context = execution_context(root, client)
        result = restore(root, store, client, context, args.receipt)
        require(result["status"] != "TERMINAL_PUBLICATION_RECOVERY_REQUIRED",
                "TERMINAL_PUBLICATION_RECOVERY_REQUIRED: exact once-only outputs are retained in the verified manifest; publish them without rerunning research")
    elif args.command == "begin":
        client = GitHub(os.environ["GITHUB_REPOSITORY"])
        context = execution_context(root, client)
        begin(root, store, args.stage, context, args.receipt)
    elif args.command == "start":
        mark_started(args.receipt)
    elif args.command == "seal":
        seal(root, store, read_json(args.receipt), args.outcome)
    elif args.command == "verify-upload":
        start = read_json(args.receipt)
        client = GitHub(start["context"]["repository"])
        result = verify_upload(root, store, client, start["context"], os.environ.get("STORE_ARTIFACT_ID"),
                               os.environ.get("STORE_ARTIFACT_DIGEST"), os.environ.get("SIGNALS_ARTIFACT_ID"),
                               os.environ.get("SIGNALS_ARTIFACT_DIGEST"))
        write_json(args.proof, result)
        output(verified=True)
    elif args.command == "publish":
        proof = read_json(args.proof) if args.proof and Path(args.proof).exists() else None
        publication = authorize_publication(root, store, read_json(args.receipt), args.outcome, proof)
        require(bool(args.publication), "publication receipt path is required")
        write_json(args.publication, publication)
    else:
        check_publication(root, read_json(args.publication), args.command)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (CheckpointError, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, EOFError) as error:
        print("PLAN24 persistence blocked: %s: %s" % (type(error).__name__, str(error)[:400]), file=sys.stderr)
        sys.exit(1)
