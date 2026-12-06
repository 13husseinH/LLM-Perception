"""Explicit public projection and standalone downloads for the local dashboard."""

import csv
import io
import json
from collections import Counter
from html import escape

from xai_vision.reliability import FAILURES, RESPONSES

FIELDS = (
    "id",
    "sample_id",
    "split",
    "condition",
    "state",
    "expected",
    "status",
    "answer",
    "failure",
)


def project(run_id: str, report: dict, rows: list[dict]) -> dict:
    run = report["run"]
    settings = run["settings"]
    protocol, profile = settings["protocol"], settings["profile"]
    projected = [{key: r[key] for key in FIELDS} for r in rows]
    state = report["progress"]["status"]
    if state not in {"ready", "running", "paused", "cancelled", "finished"}:
        raise ValueError("Unknown run state")
    for row in projected:
        operational = row["state"]
        if operational not in {"pending", "claimed", "responded", "failed", "uncertain"}:
            raise ValueError("Unknown observation state")
        if operational == "responded":
            valid = row["status"] in RESPONSES and row["failure"] is None
        elif operational in {"failed", "uncertain"}:
            valid = row["failure"] in FAILURES | {"interrupted"} and row["status"] is None
        else:
            valid = row["failure"] is None and row["status"] is None
        if not valid:
            raise ValueError("Observation state and outcome disagree")
        if state == "finished" and operational in {"pending", "claimed"}:
            raise ValueError("Unfinished observations in finished report")
    pairs = {(r["sample_id"], r["condition"]) for r in rows}
    samples = {r["sample_id"] for r in rows}
    if pairs != {(s, c) for s in samples for c in ("original", "image_free")} or len(pairs) != len(
        rows
    ):
        raise ValueError("Missing or duplicate condition")
    groups = []
    for group in report["groups"]:
        subset = [
            r
            for r in projected
            if r["split"] == group["split"] and r["condition"] == group["condition"]
        ]
        if (len(subset), sum(r["state"] == "responded" for r in subset)) != (
            group["planned"],
            group["responses"],
        ) or len(group["metrics"]) != 2:
            raise ValueError("Group denominators disagree with observations")
        public_group = {
            key: group[key]
            for key in ("split", "condition", "planned", "responses", "correct", "observed_success")
        }
        public_group["metrics"] = [
            {
                key: m[key]
                for key in (
                    "id",
                    "version",
                    "population",
                    "numerator",
                    "denominator",
                    "ci95",
                    "ci_unavailable_reason",
                )
            }
            for m in group["metrics"]
        ]
        groups.append(public_group)
    if (
        sum(g["planned"] for g in groups) != len(rows)
        or {(g["split"], g["condition"]) for g in groups}
        != {(s, c) for s in ("development", "held_out") for c in ("original", "image_free")}
        or len(groups) != 4
    ):
        raise ValueError("Missing or duplicated metric groups")
    summary = dict(
        id=run_id,
        model=profile["model"],
        provider=profile["provider"],
        dataset=protocol["dataset"],
        status=report["progress"]["status"],
        planned=len(rows),
        responses=sum(r["state"] == "responded" for r in rows),
        failures=sum(r["state"] in {"failed", "uncertain"} for r in rows),
        outcomes=dict(Counter(r["failure"] or r["status"] or r["state"] for r in rows)),
        started_at=run["started_at"],
    )
    return dict(
        summary=summary,
        schema=report["export_version"],
        metric=protocol["metric_version"],
        parser=protocol["parser"],
        prompt=protocol["prompt"],
        manifest=protocol["manifest_sha256"],
        replicate=protocol["replicate"],
        groups=groups,
        observations=projected,
        bootstrap={k: report["bootstrap"][k] for k in ("seed", "unit", "draws", "method")},
        limitations=report["limitations"],
    )


def spreadsheet_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def comparison_download(comparison: dict, format: str) -> tuple[str, str]:
    if format == "json":
        return json.dumps(comparison, allow_nan=False, indent=2), "application/json"
    first, second = comparison["configurations"]
    headers = (
        "First run",
        "Second run",
        "Split",
        "Condition",
        "Metric version",
        "Eligible pairs",
        "Candidate pairs",
        "Difference (first minus second)",
        "95% lower",
        "95% upper",
    )
    rows = []
    for group in comparison["paired"]:
        m = group["first_minus_second"]
        rows.append(
            (
                first["run_id"],
                second["run_id"],
                group["split"],
                group["condition"],
                m["version"],
                m["denominator"],
                m["candidates"],
                m["value"],
                *(m["ci95"] or [None, None]),
            )
        )
    if format == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(spreadsheet_cell(v) if isinstance(v, str) else v for v in row)
        return stream.getvalue(), "text/csv"
    return (
        "<!doctype html><html lang=en><meta charset=utf-8><title>Paired comparison</title><h1>Paired success difference</h1>"
        + table(headers, rows)
        + "</html>",
        "text/html",
    )


def html_value(v: object) -> str:
    return escape("Unavailable" if v is None else str(v))


def table(headers: tuple, rows: list) -> str:
    heading = "".join(f'<th scope="col">{html_value(k)}</th>' for k in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{html_value(v)}</td>" for v in row) + "</tr>" for row in rows
    )
    return f"<table><thead><tr>{heading}</tr></thead><tbody>{body}</tbody></table>"


def download(run: dict, format: str) -> tuple[str, str]:
    if format == "json":
        return json.dumps(run, ensure_ascii=True, allow_nan=False, indent=2), "application/json"
    if format == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        fields = ("run_id", "schema", "metric", "parser", *FIELDS)
        writer.writerow(fields)
        for obs in run["observations"]:
            values = [
                run["summary"]["id"],
                run["schema"],
                run["metric"],
                run["parser"],
                *(obs[k] for k in FIELDS),
            ]
            writer.writerow(spreadsheet_cell(v) for v in values)
        return stream.getvalue(), "text/csv"

    summary = run["summary"]
    metrics = [
        [g["split"], g["condition"], m["id"], m["numerator"], m["denominator"], m["ci95"]]
        for g in run["groups"]
        for m in g["metrics"]
    ]
    parts = [
        "<!doctype html><html lang=en><meta charset=utf-8><title>Benchmark report</title>",
        f"<h1>{html_value(summary['model'])}</h1><p>{html_value(summary['status'])} · {html_value(summary['responses'])}/{html_value(summary['planned'])} responses</p>",
        f"<p>{html_value(run['schema'])} · {html_value(run['metric'])} · {html_value(run['parser'])}</p>",
        f"<p>{html_value(run['prompt'])}</p><p>{html_value(run['limitations'])}</p>",
        "<h2>Condition metrics</h2>",
        table(
            ("Split", "Condition", "Metric", "Numerator", "Denominator", "95% interval"), metrics
        ),
        "<h2>Observations</h2>",
        table(FIELDS, [[r[k] for k in FIELDS] for r in run["observations"]]),
        "</html>",
    ]
    return "\n".join(parts), "text/html"
