import csv
import io
import json
import shutil
import sqlite3
import time
from collections import Counter
from contextlib import closing
from threading import Event

import pytest
from fastapi.testclient import TestClient

from backend import dashboard, dashboard_jobs
from backend.dashboard_jobs import Jobs
from backend.main import app
from xai_vision.benchmark import canonical_json, digest
from xai_vision.benchmark_report import read_snapshot
from xai_vision.dashboard_report import download, project


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "RESULTS", tmp_path)
    monkeypatch.setattr(dashboard, "jobs", Jobs(tmp_path / "jobs", dashboard.MANIFEST))
    with TestClient(app, base_url="http://localhost/api/v1/") as http:
        yield http


def test_saved_runs_comparison_and_export(client):
    catalog = client.get("runs").json()
    assert catalog["errors"] == []
    summaries = {r["id"]: r for r in catalog["runs"]}
    assert summaries["gemini"]["outcomes"] == {"invalid": 96, "abstention": 2, "answer": 2}
    assert summaries["groq"]["outcomes"] == {
        "rate_limit": 19,
        "answer": 50,
        "invalid": 7,
        "truncated": 24,
    }
    groq = client.get("runs/groq").json()
    assert groq["summary"]["responses"] == 81 and groq["summary"]["failures"] == 19
    case = next(r for r in groq["observations"] if r["failure"] == "rate_limit")
    pair = client.get("runs/groq/cases/" + case["sample_id"] + "?raw=true").json()
    assert {r["condition"] for r in pair["conditions"]} == {"original", "image_free"}
    assert all(r["raw_text"] is None for r in pair["conditions"])
    assert len(pair["box"]) == 4 and client.get(
        pair["image"].replace("/api/v1/", "")
    ).content.startswith(b"\x89PNG")
    compared = client.get("compare", params={"first": "gemini", "second": "groq"}).json()
    assert [
        (r["first_minus_second"]["denominator"], r["first_minus_second"]["candidates"])
        for r in compared["paired"]
    ] == [(7, 10), (10, 10), (24, 40), (40, 40)]
    for fmt in ("csv", "json", "html"):
        paired_download = client.get(
            "compare/export", params={"first": "gemini", "second": "groq", "format": fmt}
        )
        assert paired_download.status_code == 200 and "24" in paired_download.text
        assert "raw_text" not in paired_download.text
        result = client.get("runs/groq/export", params={"format": fmt})
        assert result.status_code == 200 and "attachment" in result.headers["Content-Disposition"]
        assert all(
            k not in result.text for k in ("raw_text", "attempt_id", "endpoint", "raw_sha256")
        )
    assert client.get("runs/missing").status_code == 404
    assert client.get("runs/groq/cases/nope").status_code == 404
    assert client.get("samples/missing/image").status_code == 404
    assert client.get("runs/groq/export?format=sql").status_code == 422
    assert client.post("jobs", json={"model": "gemini"}).status_code == 422
    assert client.post("jobs", json={"path": "private"}).status_code == 422
    assert (
        client.post("jobs", json={}, headers={"origin": "https://unrelated.example"}).status_code
        == 403
    )
    assert client.get("runs", headers={"host": "unrelated.example"}).status_code == 403


def test_local_raw_answer_bound_to_attempt_and_hash(client, tmp_path):
    _, rows = read_snapshot(dashboard.SAVED / "gemini")
    row = rows[0].copy()
    # Use a local copy of the portable snapshot with a known fixture envelope.
    raw = {"text": "<unsafe model text>"}
    row["raw_sha256"] = digest(canonical_json(raw).encode())
    record = dict(response=dict(raw=raw, text=raw["text"]), attempt_id=row["attempt_id"])
    path = tmp_path / "raw.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE cases(id,record,checksum)")
        encoded = canonical_json(record)
        db.execute(
            "INSERT INTO cases VALUES(?,?,?)", (row["id"], encoded, digest(encoded.encode()))
        )
        db.commit()
    assert dashboard.raw_answer(path, row) == raw["text"]
    assert dashboard.raw_answer(path, row | {"attempt_id": "other"}) is None
    assert dashboard.raw_answer(path, row | {"raw_sha256": "other"}) is None


def test_incompatible_damaged_and_partial_snapshots(client, tmp_path):
    folder = tmp_path / "m6/imports/alternate"
    shutil.copytree(dashboard.SAVED / "gemini", folder)

    def edit_report(change):
        path = folder / "report.json"
        content = json.loads(path.read_bytes())
        change(content)
        path.write_bytes(json.dumps(content).encode())
        hashes = json.loads((folder / "checksums.json").read_bytes())
        hashes[path.name] = digest(path.read_bytes())
        (folder / "checksums.json").write_text(json.dumps(hashes))

    duplicate = client.get("compare?first=gemini&second=saved-alternate")
    assert duplicate.status_code == 409 and "same recorded run" in duplicate.json()["detail"]
    edit_report(lambda r: r["groups"][0]["metrics"][1].update(version="previous"))
    metric = client.get("compare?first=groq&second=saved-alternate")
    assert metric.status_code == 409 and "metric definitions" in metric.json()["detail"]
    edit_report(lambda r: r["run"]["settings"]["protocol"].update(parser="bounded-token-0.9"))
    assert client.get("runs/saved-alternate").json()["parser"] == "bounded-token-0.9"
    endpoint = "compare?first=groq&second=saved-alternate"
    assert (
        client.get(endpoint).status_code == 409
        and "parser" in client.get(endpoint).json()["detail"]
    )
    edit_report(lambda r: r["progress"].update(status="cancelled"))
    assert "finished" in client.get(endpoint).json()["detail"]
    (folder / "observations.csv").write_bytes(b"changed")
    assert client.get("runs/saved-alternate").status_code == 422
    assert client.get("runs").json()["errors"][0]["id"] == "saved-alternate"


# A job makes 100 durable SQLite commits. That takes about 2 s locally but has
# exceeded 10 s on shared Windows CI runners, so the deadline is generous. Polling
# returns as soon as the job ends, so a passing run does not wait for it.
JOB_DEADLINE_SECONDS = 60


def wait_job(client, job_id, timeout=JOB_DEADLINE_SECONDS):
    deadline = time.monotonic() + timeout
    while True:
        value = client.get("jobs/" + job_id).json()
        if value["status"] not in {"queued", "running", "cancelling"}:
            return value
        if time.monotonic() >= deadline:
            pytest.fail(
                f"Local job did not finish within {timeout} s: "
                f"{value['status']}, {value['processed']} of {value['planned']} processed"
            )
        time.sleep(0.1)


def test_job_lifecycle(client, monkeypatch):
    entered, release = Event(), Event()
    real = dashboard_jobs.execute

    def controlled(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        return real(*args, **(kwargs | {"mock_interval_seconds": 0}))

    monkeypatch.setattr(dashboard_jobs, "execute", controlled)
    queued = client.post("jobs", json={}).json()
    try:
        assert entered.wait(3)
        assert client.post("jobs", json={}).status_code == 409
        assert client.post("jobs/" + queued["id"] + "/cancel").json()["status"] == "cancelling"
    finally:
        release.set()
    cancelled = wait_job(client, queued["id"])
    assert cancelled["status"] == "cancelled" and cancelled["processed"] == 0
    run = client.get("runs/" + queued["id"]).json()
    assert run["summary"]["status"] == "cancelled" and run["summary"]["outcomes"] == {
        "pending": 100
    }
    assert (
        client.get("compare", params={"first": queued["id"], "second": "groq"}).status_code == 409
    )
    finished = wait_job(client, client.post("jobs", json={"model": "mock-abstain"}).json()["id"])
    assert finished["status"] == "finished" and finished["processed"] == 100
    run = client.get("runs/" + finished["id"]).json()
    assert run["summary"]["outcomes"] == {"abstention": 100}
    path = f"runs/{finished['id']}/cases/{run['observations'][0]['sample_id']}"
    assert all(
        r["raw_text"] == "unknown" for r in client.get(path + "?raw=true").json()["conditions"]
    )
    assert all(r["raw_text"] is None for r in client.get(path).json()["conditions"])
    assert len(client.get("jobs").json()) == 2


def test_export_escapes_untrusted_text_and_formula_cells():
    report, rows = read_snapshot(dashboard.SAVED / "gemini")
    run = project("gemini", report, rows)
    run["summary"]["model"] = "<b>model</b>"
    run["observations"][0]["answer"] = " \t=untrusted"
    run["observations"][1]["answer"] = "<script>untrusted</script>"
    document, _ = download(run, "html")
    assert "<script>" not in document and "&lt;script&gt;" in document and "&lt;b&gt;" in document
    text, _ = download(run, "csv")
    assert list(csv.DictReader(io.StringIO(text)))[0]["answer"] == "' \t=untrusted"
    assert Counter(r["state"] for r in json.loads(download(run, "json")[0])["observations"]) == {
        "responded": 100
    }
