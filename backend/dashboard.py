"""Loopback API for verified museum snapshots and local fixture jobs."""

import json
import os
import re
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from backend.dashboard_jobs import JobConfig, Jobs
from xai_vision.benchmark import (
    MANIFEST_SHA256,
    MuseumManifest,
    canonical_json,
    digest,
    load_benchmark,
)
from xai_vision.benchmark_report import compare_snapshots, read_snapshot
from xai_vision.dashboard_report import comparison_download, download, project
from xai_vision.storage import safe_child

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"
SAVED = ROOT / "docs/assets/m5"
RESULTS = ROOT / "results"
jobs = Jobs(Path(os.environ.get("XAI_DASHBOARD_JOBS", RESULTS / "m6/jobs")), MANIFEST)


def local_request(request: Request) -> None:
    local = {"localhost", "127.0.0.1", "::1"}
    if request.url.hostname not in local:
        raise HTTPException(403, "The dashboard requires a loopback host.")
    origin = request.headers.get("origin")
    if origin:
        try:
            source = urlsplit(origin)
            allowed = source.hostname in local and source.scheme in {"http", "https"}
        except ValueError:
            allowed = False
        if not allowed:
            raise HTTPException(403, "The dashboard requires a local origin.")


router = APIRouter(prefix="/api/v1", dependencies=[Depends(local_request)])


def sources() -> dict[str, Path]:
    paths = {p: SAVED / p for p in ("gemini", "groq") if (SAVED / p).is_dir()}
    imports = RESULTS / "m6/imports"
    if imports.is_dir():
        for folder in sorted(imports.iterdir()):
            if (
                re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", folder.name)
                and folder.is_dir()
                and not folder.is_symlink()
            ):
                paths["saved-" + folder.name] = safe_child(imports, folder.name)
    for job_id in jobs.saved():
        folder = safe_child(jobs.folder(job_id), "snapshot")
        if folder.is_dir():
            paths[job_id] = folder
    return paths


def location(run_id: str) -> Path:
    path = sources().get(run_id)
    if path is None:
        raise HTTPException(404, "Unknown saved run.")
    return path


def snapshot(run_id: str, path: Path) -> tuple[dict, tuple[dict, list[dict]]]:
    try:
        report, rows = read_snapshot(path)
        if report["export_version"] != "museum-report-1.0":
            raise ValueError("Unknown report version")
        if len(rows) != 100 or len({r["id"] for r in rows}) != 100:
            raise ValueError("Unexpected observation population")
        return project(run_id, report, rows), (report, rows)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            422, "Snapshot is incomplete, corrupt or uses an unsupported schema."
        ) from exc


@router.get("/runs")
def list_runs() -> dict:
    runs, errors = [], []
    for run_id, path in sources().items():
        try:
            data, _ = snapshot(run_id, path)
            runs.append(data["summary"])
        except HTTPException as exc:
            errors.append(dict(id=run_id, message=exc.detail))
    return dict(runs=runs, errors=errors)


@router.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    return snapshot(run_id, location(run_id))[0]


@lru_cache(maxsize=1)
def museum() -> tuple[MuseumManifest, dict[str, bytes]]:
    return load_benchmark(MANIFEST)


@router.get("/samples/{sample_id}/image")
def image(sample_id: str) -> Response:
    content = museum()[1].get(sample_id)
    if content is None:
        raise HTTPException(404, "Unknown museum photograph.")
    return Response(content, media_type="image/png")


def raw_answer(path: Path, row: dict) -> str | None:
    if row["state"] != "responded" or not path.is_file():
        return None
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            stored = db.execute(
                "SELECT record,checksum FROM cases WHERE id=?", (row["id"],)
            ).fetchone()
        if not stored or digest(stored[0].encode()) != stored[1]:
            return None
        record = json.loads(stored[0])
        if (
            record.get("attempt_id") != row["attempt_id"]
            or digest(canonical_json(record["response"]["raw"]).encode()) != row["raw_sha256"]
        ):
            return None
        return record["response"]["text"]
    except (sqlite3.Error, OSError, KeyError, ValueError, TypeError):
        return None


@router.get("/runs/{run_id}/cases/{sample_id}")
def inspect_case(run_id: str, sample_id: str, response: Response, raw: bool = False) -> dict:
    data, (_, rows) = snapshot(run_id, location(run_id))
    selected = [r for r in rows if r["sample_id"] == sample_id]
    if not selected:
        raise HTTPException(404, "Unknown case.")
    sample = (
        next((s for s in museum()[0].samples if s.id == sample_id), None)
        if data["manifest"] == MANIFEST_SHA256
        else None
    )
    if sample and any(
        r["image_sha256"] != (sample.view_sha256 if r["condition"] == "original" else None)
        for r in selected
    ):
        sample = None
    private = None
    if run_id in {"gemini", "groq"}:
        private = safe_child(RESULTS / "m5-v1", run_id + ".sqlite")
    elif re.fullmatch("[0-9a-f]{32}", run_id):
        private = safe_child(jobs.folder(run_id), "run.sqlite")
    response.headers["Cache-Control"] = "no-store"
    public = {r["id"]: r for r in data["observations"]}
    return dict(
        sample_id=sample_id,
        accession=sample.accession if sample else None,
        image=f"/api/v1/samples/{sample_id}/image" if sample else None,
        box=sample.box if sample else None,
        conditions=[
            dict(**public[r["id"]], raw_text=raw_answer(private, r) if raw and private else None)
            for r in selected
        ],
    )


@router.get("/compare")
def comparison(first: str, second: str) -> dict:
    left, right = location(first), location(second)
    if first == second:
        raise HTTPException(409, "Choose two distinct runs.")
    left_run, first_snapshot = snapshot(first, left)
    right_run, second_snapshot = snapshot(second, right)
    try:
        result = compare_snapshots(first_snapshot, second_snapshot)
        definitions = [
            sorted(
                (g["split"], g["condition"], m["id"], m["version"], m["population"])
                for g in run["groups"]
                for m in g["metrics"]
            )
            for run in (left_run, right_run)
        ]
        if definitions[0] != definitions[1] or left_run["bootstrap"] != right_run["bootstrap"]:
            raise ValueError("Incompatible metric definitions or bootstrap settings")
        if (
            left_run["summary"]["started_at"] == right_run["summary"]["started_at"]
            and first_snapshot[1] == second_snapshot[1]
        ):
            raise ValueError("Both exports contain the same recorded run")
        for config, run in zip(result["configurations"], (left_run, right_run), strict=True):
            config["run_id"] = run["summary"]["id"]
            config["versions"] = {k: run[k] for k in ("schema", "parser", "metric", "manifest")}
            config["profile"] = {
                k: config["profile"].get(k) for k in ("model", "provider", "reasoning_effort")
            }
            config["groups"] = run["groups"]
        return result
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/runs/{run_id}/export")
def export_run(run_id: str, format: Literal["json", "csv", "html"]) -> Response:
    body, kind = download(get_run(run_id), format)
    return attachment(body, kind, f"{run_id}.{format}")


@router.get("/compare/export")
def export_comparison(first: str, second: str, format: Literal["json", "csv", "html"]) -> Response:
    body, kind = comparison_download(comparison(first, second), format)
    return attachment(body, kind, f"{first}-vs-{second}.{format}")


def attachment(body: str, kind: str, filename: str) -> Response:
    return Response(
        body,
        media_type=kind,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/jobs")
def list_jobs() -> list[dict]:
    return [jobs.get(i) for i in jobs.saved()]


@router.post("/jobs", status_code=202)
def start_job(config: JobConfig) -> dict:
    try:
        return jobs.start(config)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    try:
        return jobs.get(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown job.") from exc


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    try:
        return jobs.cancel(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown job.") from exc
