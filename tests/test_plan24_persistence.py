"""Synthetic persistence tests. No provider/GitHub/broker or collection is run.

Unit cases inject a small independent coverage reader; one integration case uses
the frozen completeness() function on synthetic empty markets. No score is run.
"""
import ast
from copy import deepcopy
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("persistence", ROOT / "tools/plan24_persistence.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
REPO, SHA = "owner/research", "a" * 40


def gz(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(str(path), "wt", encoding="utf-8") as stream:
        json.dump(value, stream)


def context(run_id=1):
    return dict(repository=REPO, repository_id=42, workflow_id=9, workflow_path=M.WORKFLOW,
                run_id=run_id, run_attempt=1, run_head_sha=SHA, source_sha=SHA)


def run(run_id=1, **extra):
    result = dict(id=run_id, workflow_id=9, path=M.WORKFLOW, head_branch="main", event="schedule",
                  pull_requests=[], repository={"id": 42}, head_repository={"id": 42}, status="completed",
                  head_sha=SHA, run_attempt=1, conclusion="success")
    result.update(extra)
    return result


def zip_bytes(store):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(Path(store).rglob("*")):
            if path.is_file():
                z.write(str(path), path.relative_to(store).as_posix())
    return stream.getvalue()


def artifact(artifact_id, run_id, body, name="plan24-store", **extra):
    result = dict(id=artifact_id, name=name, expired=False, size_in_bytes=len(body),
                  created_at="2026-12-13T%02d:00:00Z" % (artifact_id % 24), expires_at="2099-01-01T00:00:00Z",
                  digest="sha256:" + hashlib.sha256(body).hexdigest(),
                  workflow_run=dict(id=run_id, repository_id=42, head_repository_id=42,
                                    head_branch="main", head_sha=SHA))
    result.update(extra)
    return result


class FakeGitHub:
    def __init__(self, runs, artifacts, bodies):
        self.runs, self.artifacts, self.bodies = runs, artifacts, bodies
        self.downloads, self.api_error, self.gone = [], None, set()

    def pages(self, endpoint, key):
        if self.api_error:
            raise self.api_error
        return deepcopy(self.runs if key == "workflow_runs" else self.artifacts)

    def request(self, suffix, destination=None, artifact=False):
        if self.api_error:
            raise self.api_error
        number = int(suffix.split("/")[2])
        if destination is not None:
            self.downloads.append(number)
            if number in self.gone:
                raise M.TransportError("artifact access unverified (HTTP 410)")
            Path(destination).write_bytes(self.bodies[number])
            return None
        rows = self.runs if suffix.startswith("actions/runs/") else self.artifacts
        return deepcopy(next(row for row in rows if row["id"] == number))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root, self.store = self.base / "repo", self.base / "store"
        self.root.mkdir()
        self.store.mkdir()
        pins = {}
        for rel in ("research/PLAN24.md", "research/plan24.py", "research/plan11.py", "research/plan15.py"):
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("synthetic immutable " + rel + "\n")
            pins["file:" + rel] = M.file_sha(path)
        M.write_json(self.root / M.IDENTITY, {"identity": pins, "plan": "research/PLAN24.md"})
        gz(self.store / "markets/2026-11-11.json.gz", {"markets": [{"ticker": "A"}]})
        gz(self.store / "listings/Q/20261111.json.gz", {"files": {"1": [1, 10, "key"]}})
        gz(self.store / "extracts/Q/20261111.json.gz", {"files": {"1": {"s": {}, "h": {}}}})
        gz(self.store / "candles/2026-11-11.json.gz", {"markets": {"A": {"c": []}}})
        gz(self.store / "metar/KAAA_202611_routine.json.gz", {"rows": []})
        M.write_json(self.store / "state.json", {"failed_this_run": {}})
        hidden = self.store / ".hidden/nested/state"
        hidden.parent.mkdir(parents=True)
        hidden.write_bytes(b"hidden\x00state")
        self.complete = False
        M.write_json(self.root / M.COUNTS, self.read_counts(self.store, self.root))
        self.start = self.new_start()

    def new_start(self, stage="daily", run_id=1):
        return {"schema": 1, "stage": stage, "context": context(run_id),
                "started_at": "2000-01-01T00:00:00+00:00", "metadata_before": M.metadata_snapshot(self.root),
                "identity_sha256": M.frozen_identity(self.root), "files_before": {}, "final_pass_before": None}

    def read_counts(self, store, root):
        store = Path(store)
        needed, stored, missing, markets = 0, 0, 0, 0
        for p in (store / "listings").rglob("*.json.gz"):
            needed += len(M.read_json(p)["files"])
        for p in (store / "extracts").rglob("*.json.gz"):
            values = M.read_json(p)["files"]
            stored += len(values)
            missing += sum("s" not in v for v in values.values())
        for p in (store / "markets").glob("*.json.gz"):
            markets += len(M.read_json(p)["markets"])
        return dict(counted=M.now(), market_days_listed=110 if self.complete else 1, markets=markets,
                    files_needed=needed, files_stored=stored, files_missing=missing,
                    files_late_over_1h_by_date={}, left=dict(market_days=0 if self.complete else 109,
                    listings=0, files=needed-stored, candle_days=0, metar_files=0 if self.complete else 2),
                    failed_this_run={})

    def sealed(self, stage="daily", outcome="success", run_id=1):
        start = self.new_start(stage, run_id)
        if stage in ("daily", "final"):
            M.write_json(self.root / M.COUNTS, self.read_counts(self.store, self.root))
        return M.seal(self.root, self.store, start, outcome, self.read_counts), start

    def make_complete(self):
        self.complete = True
        M.write_json(self.store / "state.json", {"failed_this_run": {}, "final_pass": "2027-03-03T00:00:00Z"})
        M.write_json(self.root / M.COUNTS, self.read_counts(self.store, self.root))

    def signal(self):
        rec = {"signals": [], "lost": {}, "per_market": {"A": {}}, "no_price": {}, "markets": 1,
               "fill_back": 1, "boundary": 0, "delays": {}, "mrms_version": {}}
        rec["sha256"] = M.digest({k: rec[k] for k in M.SIG_KEYS})
        gz(self.store / "signals.json.gz", rec)
        M.write_json(self.root / M.SIGNAL_RECORD, {"sha256": rec["sha256"]})
        return rec

    def client(self, stage="daily", outcome="success"):
        manifest, start = self.sealed(stage, outcome)
        body = zip_bytes(self.store)
        a = artifact(1, 1, body)
        return FakeGitHub([run(1, conclusion="failure" if outcome == "failure" else "success")], [a], {1: body}), manifest, start

    def restore(self, client, target=None):
        return M.restore(self.root, target or self.base / "restored", client, context(3), self.base / "restore.json",
                         self.read_counts, lambda *_: True)

    def proof(self, stage="daily"):
        client, manifest, start = self.client(stage)
        proof = M.verify_upload(self.root, self.store, client, context(), 1, client.artifacts[0]["digest"][7:],
                                counts_reader=self.read_counts, is_ancestor=lambda *_: True)
        return proof, start


class ArchiveAndRestoreTests(Fixture):
    def test_nested_hidden_roundtrip_no_wrapper(self):
        client, _, _ = self.client()
        result = self.restore(client)
        self.assertEqual(result["status"], "RESTORED")
        self.assertEqual(M.inventory_files(self.store), M.inventory_files(self.base / "restored"))
        self.assertFalse((self.base / "restored/store").exists())

    def test_empty_store_is_error(self):
        empty = self.base / "empty"
        empty.mkdir()
        with self.assertRaisesRegex(M.CheckpointError, "empty research"):
            M.inventory_files(empty)

    def test_outer_zip_checksum_mismatch_is_rejected_before_extraction(self):
        client, _, _ = self.client()
        client.bodies[1] += b"corruption"
        report = self.restore(client)
        self.assertEqual(report["status"], "RECOVERY_INVENTORIED")
        self.assertIn("ZIP SHA-256 mismatch", report["attempts"][0]["reason"])
        self.assertEqual(list((self.base / "restored").iterdir()), [])

    def test_inner_checksum_mismatch_is_rejected(self):
        client, _, _ = self.client()
        (self.store / ".hidden/nested/state").write_bytes(b"tampered")
        body = zip_bytes(self.store)
        client.bodies[1], client.artifacts[0] = body, artifact(1, 1, body)
        self.assertEqual(self.restore(client)["status"], "RECOVERY_INVENTORIED")

    def test_zip_traversal_absolute_backslash_drive_and_duplicates_fail(self):
        cases = ["../escape", "/absolute", "a/../../escape", "a\\b", "C:bad", "a/./b", "a//b", "NUL.txt"]
        for index, name in enumerate(cases):
            with self.subTest(path=name):
                zpath = self.base / ("bad%d.zip" % index)
                with zipfile.ZipFile(zpath, "w") as zipped:
                    zipped.writestr(name, b"x")
                with self.assertRaises(M.CheckpointError):
                    M.safe_extract(zpath, self.base / ("unpack%d" % index))
        zpath = self.base / "collision.zip"
        with zipfile.ZipFile(zpath, "w") as zipped:
            zipped.writestr("A", b"a")
            zipped.writestr("a", b"b")
        with self.assertRaisesRegex(M.CheckpointError, "colliding"):
            M.safe_extract(zpath, self.base / "collision")

    def test_symlink_and_special_member_rejected(self):
        for index, mode in enumerate((stat.S_IFLNK, stat.S_IFIFO, stat.S_IFCHR)):
            zpath = self.base / ("link%d.zip" % index)
            with zipfile.ZipFile(zpath, "w") as zipped:
                info = zipfile.ZipInfo("escape")
                info.create_system = 3
                info.external_attr = (mode | 0o777) << 16
                zipped.writestr(info, b"../outside")
            with self.assertRaisesRegex(M.CheckpointError, "link or special"):
                M.safe_extract(zpath, self.base / ("link%d" % index))

    def test_existing_target_and_concurrent_promotion_are_preserved(self):
        client, _, _ = self.client()
        target = self.base / "winner"
        target.mkdir()
        (target / "evidence").write_bytes(b"preserve")
        with self.assertRaisesRegex(M.CheckpointError, "already exists"):
            self.restore(client, target)
        self.assertEqual(client.downloads, [])
        contender = self.base / "contender"
        contender.mkdir()
        with self.assertRaises(OSError):
            M.promote_no_replace(contender, target)
        self.assertEqual((target / "evidence").read_bytes(), b"preserve")

    def test_newest_corrupt_then_valid_failed_run_fallback(self):
        client, _, _ = self.client(outcome="failure")
        client.runs.append(run(2, conclusion="failure"))
        client.artifacts.append(artifact(2, 2, b"not a ZIP"))
        client.bodies[2] = b"not a ZIP"
        result = self.restore(client)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(client.downloads, [2, 1])
        self.assertEqual(result["checkpoint_status"], "partial")

    def test_expired_artifact_skipped_only_on_inventory_evidence(self):
        client, _, _ = self.client()
        client.runs.append(run(2))
        client.artifacts.append(artifact(2, 2, client.bodies[1], expired=True))
        client.bodies[2] = client.bodies[1]
        self.assertEqual(self.restore(client)["artifact_id"], 1)
        self.assertEqual(client.downloads, [1])

    def test_ambiguous_410_does_not_fall_back_or_bootstrap(self):
        client, _, _ = self.client()
        client.runs.append(run(2))
        client.artifacts.append(artifact(2, 2, client.bodies[1]))
        client.bodies[2] = client.bodies[1]
        client.gone.add(2)
        with self.assertRaises(M.TransportError):
            self.restore(client)
        self.assertEqual(client.downloads, [2])
        self.assertFalse((self.base / "restored").exists())
        receipt = M.read_json(self.base / "restore.json")
        self.assertEqual(receipt["status"], "ARTIFACT_ACCESS_UNVERIFIED")
        self.assertEqual(receipt["attempts"][0]["status"], "ACCESS_UNVERIFIED")

    def test_wrong_workflow_repo_branch_and_pr_never_downloaded(self):
        client, _, _ = self.client()
        for aid, changes in enumerate(({"event": "pull_request"}, {"head_repository": {"id": 99}},
                                       {"workflow_id": 100}, {"head_branch": "feature"},
                                       {"pull_requests": [{"id": 5}]}, {"path": ".github/workflows/other.yml"}), start=2):
            client.runs.append(run(aid, **changes))
            client.artifacts.append(artifact(aid, aid, client.bodies[1]))
            client.bodies[aid] = client.bodies[1]
        self.restore(client)
        self.assertEqual(client.downloads, [1])

    def test_artifact_metadata_repository_mismatch_never_downloaded(self):
        client, _, _ = self.client()
        client.artifacts[0]["workflow_run"]["head_repository_id"] = 99
        self.assertEqual(self.restore(client)["status"], "RECOVERY_INVENTORIED")
        self.assertEqual(client.downloads, [])

    def test_api_failure_does_not_bootstrap_or_recollect(self):
        client = FakeGitHub([], [], {})
        client.api_error = M.TransportError("HTTP 403")
        with self.assertRaises(M.TransportError):
            self.restore(client)
        self.assertFalse((self.base / "restored").exists())
        self.assertEqual(client.downloads, [])

    def test_historical_counts_recovery_only_after_complete_inventory(self):
        report = self.restore(FakeGitHub([], [], {}))
        self.assertEqual(report["status"], "RECOVERY_INVENTORIED")
        self.assertEqual(report["workflow_runs_inventoried"], 0)
        self.assertEqual(report["repository_artifacts_inventoried"], 0)
        self.assertEqual(M.file_sha(self.root / M.COUNTS), report["historical_counts_sha256"])

    def test_new_plan_bootstrap_only_after_complete_inventory(self):
        (self.root / M.COUNTS).unlink()
        result = self.restore(FakeGitHub([], [], {}))
        self.assertEqual(result["status"], "FIRST_COLLECTION")
        self.assertEqual(list((self.base / "restored").iterdir()), [])

    def test_partial_checkpoint_with_committed_signal_identity_is_preserved(self):
        client, _, _ = self.client()
        M.write_json(self.root / M.SIGNAL_RECORD, {"sha256": "a" * 64})
        result = self.restore(client)
        self.assertEqual(result["status"], "RESTORED")
        self.assertEqual(result["signals_restore_status"], "PARTIAL_COLLECTION_PRESERVED")
        self.assertEqual(client.downloads, [1])

    def test_complete_collection_survives_unavailable_signal_archive(self):
        self.make_complete()
        client, _, _ = self.client("final")
        M.write_json(self.root / M.SIGNAL_RECORD, {"sha256": "a" * 64})
        result = self.restore(client)
        self.assertEqual(result["status"], "RESTORED")
        self.assertEqual(result["signals_restore_status"], "MISSING_VERIFIED_SIGNALS")

    def test_restore_manifest_counts_mismatch_is_not_accepted(self):
        client, _, _ = self.client()
        manifest = M.read_json(self.store / M.MANIFEST)
        manifest["counts"]["markets"] = 26022
        manifest["counts_sha256"] = M.digest(manifest["counts"])
        M.write_json(self.store / M.MANIFEST, manifest)
        body = zip_bytes(self.store)
        client.bodies[1], client.artifacts[0] = body, artifact(1, 1, body)
        self.assertEqual(self.restore(client)["status"], "RECOVERY_INVENTORIED")

    def test_malformed_nested_payload_falls_back_using_real_frozen_reader(self):
        shutil.rmtree(self.store)
        self.store.mkdir()
        gz(self.store / "markets/2026-11-11.json.gz", {"markets": []})
        M.write_json(self.store / "state.json", {"failed_this_run": {}})
        real = lambda store, root: M.collector_counts(store, ROOT)
        M.write_json(self.root / M.COUNTS, real(self.store, self.root))
        start = self.new_start()
        M.seal(self.root, self.store, start, "success", real)
        old = zip_bytes(self.store)
        gz(self.store / "markets/2026-11-11.json.gz", {"markets": [{"station": "FAKE"}]})
        manifest = M.read_json(self.store / M.MANIFEST)
        manifest["context"]["run_id"] = 2
        manifest["files"] = M.inventory_files(self.store)
        M.write_json(self.store / M.MANIFEST, manifest)
        corrupt = zip_bytes(self.store)
        client = FakeGitHub([run(1), run(2)], [artifact(1, 1, old), artifact(2, 2, corrupt)], {1: old, 2: corrupt})
        result = M.restore(self.root, self.base / "restored", client, context(3), self.base / "restore.json",
                           real, lambda *_: True)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(client.downloads, [2, 1])
        self.assertIn("malformed checkpoint coverage", result["attempts"][0]["reason"])

    def test_corrupt_inner_gzip_falls_back_using_real_frozen_reader(self):
        shutil.rmtree(self.store)
        self.store.mkdir()
        path = self.store / "markets/2026-11-11.json.gz"
        path.parent.mkdir()
        payload = gzip.compress(b'{"markets": []}', mtime=0)
        path.write_bytes(payload)
        M.write_json(self.store / "state.json", {})
        real = lambda store, root: M.collector_counts(store, ROOT)
        M.write_json(self.root / M.COUNTS, real(self.store, self.root))
        M.seal(self.root, self.store, self.new_start(), "success", real)
        old = zip_bytes(self.store)
        corrupt = bytearray(payload)
        corrupt[10] = 0x07  # Reserved DEFLATE BTYPE=3, with a valid gzip header.
        path.write_bytes(corrupt)
        manifest = M.read_json(self.store / M.MANIFEST)
        manifest["context"]["run_id"] = 2
        manifest["files"] = M.inventory_files(self.store)
        M.write_json(self.store / M.MANIFEST, manifest)
        bad = zip_bytes(self.store)
        client = FakeGitHub([run(1), run(2)], [artifact(1, 1, old), artifact(2, 2, bad)], {1: old, 2: bad})
        result = M.restore(self.root, self.base / "restored", client, context(3), self.base / "restore.json",
                           real, lambda *_: True)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(client.downloads, [2, 1])
        self.assertIn("invalid block type", result["attempts"][0]["reason"])
        self.assertEqual((self.base / "restored/markets/2026-11-11.json.gz").read_bytes(), payload)

    def test_malformed_manifest_context_falls_back(self):
        client, manifest, _ = self.client()
        manifest["context"] = [1]
        M.write_json(self.store / M.MANIFEST, manifest)
        bad = zip_bytes(self.store)
        client.runs.append(run(2))
        client.artifacts.append(artifact(2, 2, bad))
        client.bodies[2] = bad
        result = self.restore(client)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(client.downloads, [2, 1])
        self.assertEqual(result["attempts"][0]["status"], "REJECTED")

    def test_corrupt_separate_signals_gzip_falls_back_but_transport_does_not(self):
        self.make_complete()
        client, _, _ = self.client("final")
        signal = self.signal()
        directory = self.base / "separate-signals"
        directory.mkdir()
        payload = gzip.compress(json.dumps(signal).encode("utf-8"), mtime=0)
        path = directory / "signals.json.gz"
        path.write_bytes(payload)
        good = zip_bytes(directory)
        corrupt = bytearray(payload)
        corrupt[10] = 0x07
        path.write_bytes(corrupt)
        bad = zip_bytes(directory)
        client.runs.append(run(2))
        client.artifacts.extend([artifact(2, 1, good, "plan24-signals"), artifact(3, 2, bad, "plan24-signals")])
        client.bodies.update({2: good, 3: bad})
        request = client.request
        def transport_failure(suffix, destination=None, artifact=False):
            if suffix == "actions/artifacts/3/zip":
                client.downloads.append(3)
                raise M.TransportError("HTTP 503")
            return request(suffix, destination, artifact)
        with patch.object(client, "request", side_effect=transport_failure):
            with self.assertRaises(M.TransportError):
                self.restore(client)
        self.assertEqual(client.downloads, [1, 3])
        self.assertFalse((self.base / "restored").exists())
        client.downloads.clear()
        result = self.restore(client)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(result["signals_restore_status"], "RESTORED")
        self.assertEqual(client.downloads, [1, 3, 2])
        self.assertIn("invalid block type", result["attempts"][1]["reason"])
        self.assertEqual((self.base / "restored/signals.json.gz").read_bytes(), payload)

    def test_malformed_terminal_signal_metadata_falls_back(self):
        self.make_complete()
        start = self.new_start("signals")
        self.signal()
        manifest = M.seal(self.root, self.store, start, "success", self.read_counts)
        old = zip_bytes(self.store)
        manifest["context"]["run_id"] = 2
        manifest["terminal_outputs"][M.SIGNAL_RECORD] = "[]"
        manifest["publication_files"][M.SIGNAL_RECORD] = hashlib.sha256(b"[]").hexdigest()
        M.write_json(self.store / M.MANIFEST, manifest)
        bad = zip_bytes(self.store)
        (self.root / M.SIGNAL_RECORD).unlink()
        client = FakeGitHub([run(1), run(2)], [artifact(1, 1, old), artifact(2, 2, bad)], {1: old, 2: bad})
        result = self.restore(client)
        self.assertEqual(result["artifact_id"], 1)
        self.assertEqual(client.downloads, [2, 1])
        self.assertEqual(result["status"], "TERMINAL_PUBLICATION_RECOVERY_REQUIRED")
        self.assertEqual(set(result["terminal_publication_pending"]), {M.SIGNAL_RECORD})


class CheckpointAndPublicationTests(Fixture):
    def test_counts_are_logical_records_not_archive_members(self):
        manifest, _ = self.sealed()
        self.assertNotEqual(manifest["counts"]["files_stored"], len(manifest["files"]))
        self.assertEqual(manifest["counts"]["files_stored"], 1)
        self.assertEqual(manifest["checkpoint_status"], "partial")
        self.assertFalse(manifest["collection_complete"])

    def test_stale_counts_and_changed_frozen_source_block_sealing(self):
        counts = self.read_counts(self.store, self.root)
        counts["counted"] = "1999-01-01T00:00:00Z"
        M.write_json(self.root / M.COUNTS, counts)
        with self.assertRaisesRegex(M.CheckpointError, "stale"):
            M.seal(self.root, self.store, self.start, "success", self.read_counts)
        (self.root / "research/plan24.py").write_text("changed")
        with self.assertRaisesRegex(M.CheckpointError, "frozen source"):
            M.seal(self.root, self.store, self.start, "success", self.read_counts)

    def test_count_reader_failure_cannot_become_partial_success(self):
        def broken(*_):
            raise ImportError("missing dependency")
        with self.assertRaises(ImportError):
            M.seal(self.root, self.store, self.start, "failure", broken)
        self.assertFalse((self.store / M.MANIFEST).exists())

    def test_failed_daily_can_seal_partial_but_cannot_publish(self):
        before = M.file_sha(self.root / M.COUNTS)
        manifest = M.seal(self.root, self.store, self.start, "failure", self.read_counts)
        self.assertEqual(manifest["checkpoint_status"], "partial")
        self.assertIsNone(manifest["repository_counts_sha256"])
        self.assertEqual(M.file_sha(self.root / M.COUNTS), before)
        with self.assertRaisesRegex(M.CheckpointError, "never repository"):
            M.authorize_publication(self.root, self.store, self.start, "failure")

    def test_failed_final_can_seal_only_before_new_final_pass(self):
        start = self.new_start("final")
        self.assertEqual(M.seal(self.root, self.store, start, "failure", self.read_counts)["checkpoint_status"], "partial")
        self.make_complete()
        with self.assertRaisesRegex(M.CheckpointError, "final-pass authority"):
            M.seal(self.root, self.store, start, "failure", self.read_counts)

    def test_budget_exit_zero_does_not_certify_final_completion(self):
        proof, start = self.proof("final")
        self.assertFalse(proof["manifest"]["collection_complete"])
        with self.assertRaisesRegex(M.CheckpointError, "partial final checkpoint"):
            M.authorize_publication(self.root, self.store, start, "success", proof)

    def test_no_upload_or_wrong_id_digest_blocks_publication(self):
        _, start = self.sealed()
        with self.assertRaisesRegex(M.CheckpointError, "no verified upload"):
            M.authorize_publication(self.root, self.store, start, "success")
        client, _, _ = self.client()
        with self.assertRaisesRegex(M.CheckpointError, "ID/digest"):
            M.verify_upload(self.root, self.store, client, context(), "", "", counts_reader=self.read_counts)
        with self.assertRaisesRegex(M.CheckpointError, "action/API digest"):
            M.verify_upload(self.root, self.store, client, context(), 1, "0" * 64, counts_reader=self.read_counts)

    def test_verified_upload_authorizes_only_bound_daily_counts(self):
        proof, start = self.proof()
        M.authorize_publication(self.root, self.store, start, "success", proof)
        durable = M.read_json(self.root / M.PERSISTENCE)
        self.assertEqual(durable["store_artifact_id"], 1)
        self.assertFalse(durable["collection_complete"])
        self.assertEqual(durable["counts_sha256"], M.file_sha(self.root / M.COUNTS))

    def test_changed_store_or_counts_after_upload_blocks_publication(self):
        proof, start = self.proof()
        (self.store / ".hidden/nested/state").write_bytes(b"later writer")
        with self.assertRaisesRegex(M.CheckpointError, "changed after upload"):
            M.authorize_publication(self.root, self.store, start, "success", proof)
        (self.store / ".hidden/nested/state").write_bytes(b"hidden\x00state")
        counts = M.read_json(self.root / M.COUNTS)
        counts["counted"] = M.now()
        M.write_json(self.root / M.COUNTS, counts)
        with self.assertRaisesRegex(M.CheckpointError, "stage output bytes changed|counts changed"):
            M.authorize_publication(self.root, self.store, start, "success", proof)

    def test_cross_run_upload_proof_and_unrelated_metadata_rejected(self):
        proof, start = self.proof()
        proof["context"] = deepcopy(proof["context"])
        proof["context"]["run_id"] = 999
        with self.assertRaisesRegex(M.CheckpointError, "another execution"):
            M.authorize_publication(self.root, self.store, start, "success", proof)
        proof, start = self.proof()
        M.write_json(self.root / "research/results/plan24_result.json", {"forged": True})
        with self.assertRaisesRegex(M.CheckpointError, "unrelated PLAN24"):
            M.authorize_publication(self.root, self.store, start, "success", proof)

    def test_failed_probe_preserves_fresh_once_only_receipt_only(self):
        start = self.new_start("probe")
        M.write_json(self.root / M.PROBE, {"plan": "research/PLAN24.md", "probed": M.now(), "passed": False, "problems": ["synthetic failure"]})
        (self.root / M.LOCK).write_text("numpy==2.3.4\neccodes==2.50.0\neccodeslib==2.50.0.33\n")
        M.authorize_publication(self.root, self.store, start, "failure")
        self.assertFalse((self.root / M.PERSISTENCE).exists())
        with self.assertRaisesRegex(M.CheckpointError, "fresh receipt"):
            M.authorize_publication(self.root, self.store, self.new_start("probe"), "failure")

    def test_probe_before_stage_failure_and_inconsistent_result_rejected(self):
        start = self.new_start("probe")
        start["started_at"] = None
        with self.assertRaisesRegex(M.CheckpointError, "did not execute"):
            M.authorize_publication(self.root, self.store, start, "failure")
        start = self.new_start("probe")
        M.write_json(self.root / M.PROBE, {"plan": "research/PLAN24.md", "probed": M.now(), "passed": True, "problems": []})
        (self.root / M.LOCK).write_text("numpy==2.3.4\neccodes==2.50.0\neccodeslib==2.50.0.33\n")
        with self.assertRaisesRegex(M.CheckpointError, "outcome differs"):
            M.authorize_publication(self.root, self.store, start, "failure")

    def test_signals_semantic_digest_not_gzip_byte_hash(self):
        self.make_complete()
        rec = self.signal()
        self.assertNotEqual(rec["sha256"], M.file_sha(self.store / "signals.json.gz"))
        self.assertEqual(M.check_signals(self.store, self.root, True), rec["sha256"])
        rec["markets"] = 2
        gz(self.store / "signals.json.gz", rec)
        with self.assertRaisesRegex(M.CheckpointError, "semantic SHA"):
            M.check_signals(self.store, self.root, True)

    def test_expected_signals_need_separate_verified_artifact(self):
        self.make_complete()
        self.signal()
        client, _, start = self.client("signals")
        with self.assertRaisesRegex(M.CheckpointError, "signals upload missing"):
            M.verify_upload(self.root, self.store, client, context(), 1, client.artifacts[0]["digest"][7:],
                            counts_reader=self.read_counts, is_ancestor=lambda *_: True)
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as zipped:
            zipped.write(self.store / "signals.json.gz", "signals.json.gz")
        body = stream.getvalue()
        client.artifacts.append(artifact(2, 1, body, "plan24-signals"))
        client.bodies[2] = body
        proof = M.verify_upload(self.root, self.store, client, context(), 1, client.artifacts[0]["digest"][7:],
                                2, client.artifacts[1]["digest"][7:], self.read_counts, lambda *_: True)
        M.authorize_publication(self.root, self.store, start, "success", proof)
        self.assertEqual(proof["signals"]["artifact_id"], 2)

    def test_partial_score_output_not_publishable(self):
        start = self.new_start("score")
        (self.root / "research/results/plan24_result.md").write_text("partial markdown")
        with self.assertRaisesRegex(M.CheckpointError, "never repository"):
            M.authorize_publication(self.root, self.store, start, "failure")

    def test_successful_score_without_both_outputs_cannot_be_checkpointed(self):
        self.make_complete()
        self.signal()
        start = self.new_start("score")
        with self.assertRaisesRegex(M.CheckpointError, "complete result pair"):
            M.seal(self.root, self.store, start, "success", self.read_counts)
        (self.root / "research/results/plan24_result.md").write_text("only one output\n")
        with self.assertRaisesRegex(M.CheckpointError, "complete result pair"):
            M.seal(self.root, self.store, start, "success", self.read_counts)

    def test_terminal_manifest_must_retain_all_once_only_outputs(self):
        self.make_complete()
        self.signal()
        start = self.new_start("score")
        M.write_json(self.root / "research/results/plan24_result.json", {"synthetic": True})
        (self.root / "research/results/plan24_result.md").write_text("synthetic result\n")
        manifest = M.seal(self.root, self.store, start, "success", self.read_counts)
        manifest["terminal_outputs"].pop("research/results/plan24_result.json")
        M.write_json(self.store / M.MANIFEST, manifest)
        with self.assertRaisesRegex(M.CheckpointError, "terminal recovery coverage"):
            M.verify_store(self.store, self.root, run(1), context(), self.read_counts, lambda *_: True)

    def test_signal_record_tamper_after_seal_rejected_even_when_semantic_sha_unchanged(self):
        self.make_complete()
        self.signal()
        start = self.new_start("signals")
        rec = M.read_json(self.root / M.SIGNAL_RECORD)
        rec["made"] = "2027-03-03T00:00:00Z"
        M.write_json(self.root / M.SIGNAL_RECORD, rec)
        manifest = M.seal(self.root, self.store, start, "success", self.read_counts)
        proof = dict(status="VERIFIED_UPLOAD", context=start["context"], manifest=manifest,
                     manifest_sha256=M.file_sha(self.store / M.MANIFEST), signals={"artifact_id": 2})
        rec["made"] = "2027-03-04T00:00:00Z"
        M.write_json(self.root / M.SIGNAL_RECORD, rec)
        with self.assertRaisesRegex(M.CheckpointError, "stage output bytes"):
            M.authorize_publication(self.root, self.store, start, "success", proof)

    def test_score_pair_tamper_after_seal_rejected_and_terminal_bytes_retained(self):
        self.make_complete()
        self.signal()
        start = self.new_start("score")
        result = self.root / "research/results/plan24_result.json"
        markdown = self.root / "research/results/plan24_result.md"
        M.write_json(result, {"synthetic": "result"})
        markdown.write_text("synthetic result\n")
        manifest = M.seal(self.root, self.store, start, "success", self.read_counts)
        self.assertEqual(manifest["terminal_outputs"][markdown.relative_to(self.root).as_posix()], "synthetic result\n")
        proof = dict(status="VERIFIED_UPLOAD", context=start["context"], manifest=manifest,
                     manifest_sha256=M.file_sha(self.store / M.MANIFEST), signals={"artifact_id": 2})
        markdown.write_text("replacement result\n")
        with self.assertRaisesRegex(M.CheckpointError, "stage output bytes"):
            M.authorize_publication(self.root, self.store, start, "success", proof)
        # The remote checkpoint can recover these exact terminal bytes without another score.
        body = zip_bytes(self.store)
        client = FakeGitHub([run(1)], [artifact(1, 1, body)], {1: body})
        result.unlink()
        markdown.unlink()
        receipt = self.restore(client)
        self.assertEqual(receipt["status"], "TERMINAL_PUBLICATION_RECOVERY_REQUIRED")
        self.assertEqual(set(receipt["terminal_publication_pending"]), M.stage_paths("score"))
        self.assertTrue((self.base / "restored" / M.MANIFEST).is_file())

    def test_exact_git_staging_commit_and_unrelated_rebase(self):
        def command(*args):
            p = subprocess.run(["git", "-C", str(self.root)] + list(args), capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            return p.stdout.strip()
        command("init", "-b", "main")
        command("config", "user.name", "Synthetic Test")
        command("config", "user.email", "test@example.invalid")
        command("add", ".")
        command("commit", "-m", "synthetic baseline")
        base = command("rev-parse", "HEAD")
        before = M.metadata_snapshot(self.root)
        counts = M.read_json(self.root / M.COUNTS)
        counts["counted"] = M.now()
        M.write_json(self.root / M.COUNTS, counts)
        receipt = dict(context=dict(source_sha=base), source_before=M.source_snapshot(self.root),
                       metadata_after=M.metadata_snapshot(self.root), files={M.COUNTS: M.file_sha(self.root / M.COUNTS)})
        M.check_publication(self.root, receipt, "stage-git")
        command("commit", "-m", "synthetic publication")
        M.check_publication(self.root, receipt, "check-commit")
        command("checkout", "-b", "unrelated", base)
        (self.root / "unrelated.md").write_text("unrelated upstream note\n")
        command("add", "unrelated.md")
        command("commit", "-m", "unrelated update")
        incoming = command("rev-parse", "HEAD")
        command("checkout", "main")
        command("update-ref", "refs/remotes/origin/main", incoming)
        M.check_publication(self.root, receipt, "check-rebase")
        command("rebase", "origin/main")
        M.check_publication(self.root, receipt, "check-commit")
        # A new allowed-prefix file appearing after admission is not staged.
        M.write_json(self.root / "research/results/plan24_surprise.json", {"unexpected": True})
        with self.assertRaisesRegex(M.CheckpointError, "metadata changed"):
            M.check_publication(self.root, receipt, "stage-git")


class ContractTests(unittest.TestCase):
    def test_workflow_mirrors_canonical_paths_guards_and_pins(self):
        active = (ROOT / ".github/workflows/plan24.yml").read_text()
        self.assertEqual(active, (ROOT / "cloud/workflows/plan24.yml").read_text())
        self.assertNotIn(chr(36) + "{{ github.workspace }}/../", active)
        self.assertEqual(active.count("if-no-files-found: error"), 2)
        self.assertIn("include-hidden-files: true", active)
        self.assertEqual(active.count("retention-days: 90"), 2)
        self.assertIn("group: tradebot-plan24\n  cancel-in-progress: false", active)
        self.assertIn("steps.publication.outputs.allowed == 'true'", active)
        self.assertIn("steps.store_upload.outputs.artifact-digest", active)
        self.assertNotIn("continue-on-error", active)
        for text in ("Refuse a second freeze", "Refuse a second probe", "Refuse everything after a score",
                     "actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09",
                     "actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1",
                     "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
                     "--budget-minutes 300 --final", "17 9 * * *"):
            self.assertIn(text, active)

    def test_job_environment_uses_only_available_expression_contexts(self):
        # GitHub's jobs.<job_id>.env context table excludes runner and steps:
        # https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability
        allowed = {"github", "needs", "strategy", "matrix", "vars", "secrets", "inputs"}
        def validate(source):
            block = re.search(r"(?ms)^    env:\n(.*?)^    steps:\n", source)
            self.assertIsNotNone(block, "PLAN24 job environment block is missing")
            used = set()
            for expression in re.findall(r"\$\{\{(.*?)\}\}", block.group(1), re.S):
                unquoted = re.sub(r"'(?:[^']|'')*'", "", expression)
                used.update(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*(?:\.|\[)", unquoted))
            if used - allowed:
                raise ValueError("unavailable job environment contexts: " + ", ".join(sorted(used - allowed)))
        active = (ROOT / ".github/workflows/plan24.yml").read_text()
        validate(active)
        for context_name in ("runner", "steps", "env"):
            invalid = active.replace("    env:\n", "    env:\n      BAD: " + chr(36)
                                     + "{{ " + context_name + ".temp }}/plan24_store\n", 1)
            with self.subTest(context=context_name):
                with self.assertRaisesRegex(ValueError, context_name):
                    validate(invalid)

    def test_runner_store_environment_is_initialized_before_use_without_creating_store(self):
        active = (ROOT / ".github/workflows/plan24.yml").read_text()
        setup = re.search(r"(?m)^      - name: Set the PLAN24 store path\n        run: (.+)$", active)
        self.assertIsNotNone(setup)
        self.assertLess(setup.start(), active.index("python tools/plan24_persistence.py"))
        self.assertLess(setup.start(), active.index("- name: Run the stage"))
        self.assertNotIn("PLAN24_STORE:", active[:setup.start()])
        with tempfile.TemporaryDirectory(prefix="runner temp ") as temporary:
            runner_temp = Path(temporary)
            environment_file = runner_temp / "github env"
            environment_file.touch()
            result = subprocess.run(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", setup.group(1)],
                                    env=dict(os.environ, RUNNER_TEMP=str(runner_temp), GITHUB_ENV=str(environment_file)),
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout, "")
            self.assertEqual(environment_file.read_text(), "PLAN24_STORE=" + str(runner_temp / "plan24_store") + "\n")
            self.assertFalse((runner_temp / "plan24_store").exists())

    def test_frozen_source_identity_and_python38_syntax(self):
        self.assertEqual(M.frozen_identity(ROOT), M.file_sha(ROOT / M.IDENTITY))
        ast.parse((ROOT / "tools/plan24_persistence.py").read_text(), feature_version=(3, 8))

    def test_real_frozen_completeness_on_synthetic_store_no_network(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = Path(temporary)
            gz(store / "markets/2026-11-11.json.gz", {"markets": []})
            with patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")):
                counts = M.collector_counts(store, ROOT)
            self.assertEqual(counts["market_days_listed"], 1)
            self.assertEqual(counts["markets"], 0)
            self.assertEqual(counts["files_needed"], 0)
            self.assertEqual(counts["files_stored"], 0)
            self.assertEqual(counts["left"]["market_days"], 109)

    def test_paginated_inventory_checks_total_and_duplicate_ids(self):
        client = M.GitHub(REPO)
        rows = [{"id": n} for n in range(100)]
        with patch.object(client, "request", side_effect=[{"total_count": 101, "artifacts": rows}, {"total_count": 101, "artifacts": [{"id": 100}]}]):
            self.assertEqual(len(client.pages("actions/artifacts", "artifacts")), 101)
        with patch.object(client, "request", return_value={"total_count": 101, "artifacts": []}):
            with self.assertRaisesRegex(M.CheckpointError, "truncated"):
                client.pages("actions/artifacts", "artifacts")
        with patch.object(client, "request", side_effect=[{"total_count": 101, "artifacts": rows}, {"total_count": 101, "artifacts": [{"id": 1}]}]):
            with self.assertRaisesRegex(M.CheckpointError, "duplicate"):
                client.pages("actions/artifacts", "artifacts")

    def test_github_client_only_gets_and_bounds_retries(self):
        client = M.GitHub(REPO)
        from subprocess import CompletedProcess
        for status in (410, 404, 403, 429, 500, 502, 503, 504):
            with self.subTest(status=status), patch.object(M.time, "sleep") as sleep, patch.object(
                    M.subprocess, "run", return_value=CompletedProcess([], 1, b"", ("gh: HTTP %d" % status).encode())) as mocked:
                with self.assertRaises(M.TransportError):
                    client.request("actions/artifacts/1", artifact=True)
                expected = 1 + len(client.ARTIFACT_RETRY_DELAYS) if str(status) in client.ARTIFACT_RETRY_CODES else 1
                self.assertEqual(mocked.call_count, expected)
                self.assertEqual(sleep.call_count, expected - 1)
                self.assertTrue(all(c.args[0][1:4] == ["api", "--method", "GET"] for c in mocked.call_args_list))
        with self.assertRaisesRegex(M.CheckpointError, "unsupported API"):
            client.request("portfolio/orders")

    def test_upload_metadata_404_then_available(self):
        client = M.GitHub(REPO)
        from subprocess import CompletedProcess
        replies = [CompletedProcess([], 1, b"", b"gh: HTTP 404"),
                   CompletedProcess([], 0, b'{"id": 1}', b"")]
        with patch.object(M.time, "sleep") as sleep, patch.object(M.subprocess, "run", side_effect=replies) as mocked:
            self.assertEqual(client.request("actions/artifacts/1", artifact=True), {"id": 1})
            self.assertEqual(mocked.call_count, 2)
            sleep.assert_called_once_with(client.ARTIFACT_RETRY_DELAYS[0])

    def test_zip_retry_cleans_partial_and_preserves_preexisting_file(self):
        client = M.GitHub(REPO)
        from subprocess import CompletedProcess
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "store.zip"
            statuses = iter((404, 410, 200))
            def download(command, stdout, **kwargs):
                status = next(statuses)
                stdout.write(b"complete" if status == 200 else b"partial")
                return CompletedProcess(command, int(status != 200), None, ("gh: HTTP %d" % status).encode())
            with patch.object(M.time, "sleep") as sleep, patch.object(M.subprocess, "run", side_effect=download) as mocked:
                client.request("actions/artifacts/1/zip", destination, artifact=True)
                self.assertEqual(destination.read_bytes(), b"complete")
                self.assertEqual(mocked.call_count, 3)
                self.assertEqual(sleep.call_count, 2)
                with self.assertRaises(M.TransportError):
                    client.request("actions/artifacts/1/zip", destination, artifact=True)
                self.assertEqual(mocked.call_count, 3)
                self.assertEqual(destination.read_bytes(), b"complete")

    def test_exhausted_zip_retry_removes_only_failed_attempt(self):
        client = M.GitHub(REPO)
        from subprocess import CompletedProcess
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "store.zip"
            def download(command, stdout, **kwargs):
                stdout.write(b"partial")
                return CompletedProcess(command, 1, None, b"gh: HTTP 404")
            with patch.object(M.time, "sleep"), patch.object(M.subprocess, "run", side_effect=download):
                with self.assertRaises(M.TransportError):
                    client.request("actions/artifacts/1/zip", destination, artifact=True)
                self.assertFalse(destination.exists())

    def test_nonartifact_404_is_not_retried(self):
        client = M.GitHub(REPO)
        from subprocess import CompletedProcess
        with patch.object(M.time, "sleep") as sleep, patch.object(
                M.subprocess, "run", return_value=CompletedProcess([], 1, b"", b"gh: HTTP 404")) as mocked:
            with self.assertRaises(M.TransportError):
                client.request("actions/runs/1")
            self.assertEqual(mocked.call_count, 1)
            sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
