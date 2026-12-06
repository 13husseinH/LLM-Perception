import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from xai_vision.benchmark import MuseumSample, load_benchmark
from xai_vision.benchmark_report import compare, export
from xai_vision.benchmark_runner import execute
from xai_vision.benchmark_state import journal, snapshot
from xai_vision.generative_adapters import MockGenerative, ProviderError
from xai_vision.generative_contracts import GenerativeModel, RequestFailure

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"


def fixture():
    return MockGenerative(GenerativeModel(model="mock-abstain"))


def test_process_crash_resume_and_fresh_replicate(tmp_path):
    database = tmp_path / "run.sqlite"
    child = """
import os, sys
from pathlib import Path
from xai_vision.benchmark_runner import execute
from xai_vision.generative_adapters import MockGenerative
from xai_vision.generative_contracts import GenerativeModel
class Crash(MockGenerative):
    calls = 0
    def infer(self,*args):
        self.calls += 1
        if self.calls == 4:
            os._exit(19)
        return super().infer(*args)
execute(Path(sys.argv[1]), Path(sys.argv[2]), Crash(GenerativeModel(model='mock-abstain')))
"""
    assert (
        subprocess.run(
            [sys.executable, "-c", child, str(MANIFEST), str(database)], check=False
        ).returncode
        == 19
    )
    with journal(database) as db:
        _, crashed = snapshot(db)
    frozen = [r for r in crashed if r["state"] == "responded"]
    assert len(frozen) == 3 and sum(r["state"] == "claimed" for r in crashed) == 1
    assert execute(MANIFEST, database, fixture())["new_attempts"] == 96
    assert execute(MANIFEST, database, fixture())["new_attempts"] == 0
    with journal(database) as db:
        _, final = snapshot(db)
    assert all(r in final for r in frozen)
    assert sum(r["state"] == "uncertain" for r in final) == 1
    assert len({r["attempt_id"] for r in final}) == 100
    assert len({r["plan"]["fingerprint"] for r in final}) == 51
    report = export(database, tmp_path / "snapshot")
    assert sum(g["responses"] for g in report["groups"]) == 99
    assert export(database, tmp_path / "snapshot") == report
    separate = tmp_path / "replicate.sqlite"
    assert execute(MANIFEST, separate, fixture(), replicate=1)["new_attempts"] == 100
    with journal(separate) as db:
        _, fresh = snapshot(db)
    assert {r["plan"]["id"] for r in fresh}.isdisjoint(r["plan"]["id"] for r in final)
    export(separate, tmp_path / "second")
    with pytest.raises(ValueError, match="Incompatible"):
        compare(tmp_path / "snapshot", tmp_path / "second")
    comparison = compare(tmp_path / "snapshot", tmp_path / "snapshot")
    assert len(comparison["configurations"]) == 2
    assert sum(g["first_minus_second"]["denominator"] for g in comparison["paired"]) == 99
    assert all(g["first_minus_second"]["value"] == 0 for g in comparison["paired"])
    (tmp_path / "snapshot" / "observations.csv").write_text("changed")
    with pytest.raises(ValueError, match="Export checksum"):
        compare(tmp_path / "snapshot", tmp_path / "snapshot")
    with pytest.raises(ValueError, match="different snapshot"):
        export(database, tmp_path / "snapshot")


def test_cancellation_lock_integrity_and_failures(tmp_path):
    class Limited(MockGenerative):
        def infer(self, *args):
            raise ProviderError(RequestFailure(code="rate_limit"), 0)

    adapter = Limited(GenerativeModel(model="mock-abstain"))
    path = tmp_path / "run.sqlite"
    assert execute(MANIFEST, path, adapter, cancelled=lambda: True)["status"] == "cancelled"
    assert execute(MANIFEST, path, adapter, max_new=2)["status"] == "paused"
    with pytest.raises(ValueError, match="settings changed"):
        execute(MANIFEST, path, fixture(), replicate=2)
    with journal(path) as db:
        _, rows = snapshot(db)
        assert [r["failure"]["code"] for r in rows if "failure" in r] == ["rate_limit"] * 2
        with pytest.raises(RuntimeError, match="in use"), journal(path):
            pass
        with db:
            db.execute("UPDATE cases SET record='{}' WHERE rowid=(SELECT min(rowid) FROM cases)")
    with pytest.raises(ValueError, match="checksum"):
        execute(MANIFEST, path, adapter)


def test_loader_and_schema_boundaries(tmp_path):
    manifest, views = load_benchmark(MANIFEST)
    assert len(views) == 50
    assert [
        (sum(s.expected == a and s.split == k for s in manifest.samples))
        for a in ("yes", "no")
        for k in ("development", "held_out")
    ] == [5, 20, 5, 20]
    copy = tmp_path / "copy"
    shutil.copytree(MANIFEST.parent, copy)
    (copy / manifest.samples[0].view).write_bytes(b"bad")
    with pytest.raises(ValueError, match="View checksum"):
        load_benchmark(copy / "manifest.json")
    (copy / "manifest.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="frozen"):
        load_benchmark(copy / "manifest.json")
    for update in (
        {"view": "../outside.png"},
        {"extra": 1},
        {"schema_version": "2.0"},
        {"box": [0, 0, 1, 1]},
    ):
        with pytest.raises(ValueError):
            MuseumSample.model_validate(manifest.samples[0].model_dump() | update)
    path = tmp_path / "migrate.sqlite"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE cases(id TEXT PRIMARY KEY,record TEXT NOT NULL)")
        db.execute("INSERT INTO cases VALUES('x',?)", (json.dumps({"plan": {"id": "x"}}),))
        db.execute("PRAGMA user_version=1")
    with journal(path) as db:
        assert db.execute("SELECT length(checksum) FROM cases").fetchone() == (64,)
        assert db.execute("PRAGMA user_version").fetchone() == (2,)
        db.execute("PRAGMA user_version=99")
    with sqlite3.connect(str(path) + ".v1-backup") as original:
        assert original.execute("PRAGMA user_version").fetchone() == (1,)
    with pytest.raises(ValueError, match="Unsupported"), journal(path):
        pass
