"""Single-worker SQLite journal. A separate SQLite lease releases on process exit."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from xai_vision.benchmark import canonical_json, digest
from xai_vision.storage import atomic_write


@contextmanager
def journal(path: Path) -> Iterator[sqlite3.Connection]:
    path = path.resolve()
    if path.name.endswith((".lock", ".v1-backup")) or (path.exists() and path.stat().st_nlink > 1):
        raise ValueError("Use a unique benchmark database path")
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(path) + ".lock", timeout=0)) as lease:
        try:
            lease.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            raise RuntimeError("Benchmark journal already in use or unavailable") from exc
        try:
            with closing(sqlite3.connect(path)) as db:
                if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite integrity check failed")
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 1:
                    original = db.serialize()
                    backup = path.with_name(path.name + ".v1-backup")
                    if backup.exists() and backup.read_bytes() != original:
                        raise ValueError("Existing journal migration backup differs")
                    if not backup.exists():
                        atomic_write(backup, original)
                if version == 0:
                    if db.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]:
                        raise ValueError("Unrecognized unversioned database")
                    db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                    db.execute("CREATE TABLE cases (id TEXT PRIMARY KEY, record TEXT NOT NULL)")
                    db.execute("PRAGMA user_version=1")
                    version = 1
                if version == 1:
                    db.execute("ALTER TABLE cases ADD COLUMN checksum TEXT")
                    for identity, record in db.execute("SELECT id,record FROM cases").fetchall():
                        db.execute(
                            "UPDATE cases SET checksum=? WHERE id=?",
                            (digest(record.encode()), identity),
                        )
                    db.execute("PRAGMA user_version=2")
                elif version != 2:
                    raise ValueError("Unsupported benchmark journal version")
                db.commit()
                yield db
        except sqlite3.DatabaseError as exc:
            raise ValueError("Invalid or unreadable benchmark journal") from exc


def save_case(db: sqlite3.Connection, record: dict) -> None:
    value = canonical_json(record)
    db.execute(
        "INSERT OR REPLACE INTO cases(id,record,checksum) VALUES(?,?,?)",
        (record["plan"]["id"], value, digest(value.encode())),
    )


def records(db: sqlite3.Connection) -> list[dict]:
    result = []
    for identity, raw, checksum in db.execute(
        "SELECT id,record,checksum FROM cases ORDER BY rowid"
    ):
        if digest(raw.encode()) != checksum:
            raise ValueError("Observation checksum mismatch")
        row = json.loads(raw)
        if row["plan"]["id"] != identity:
            raise ValueError("Observation identity mismatch")
        result.append(row)
    return result


def get_meta(db: sqlite3.Connection, key: str) -> dict:
    row = db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    if row is None:
        raise ValueError(f"Missing benchmark metadata: {key}")
    value, checksum = json.loads(row[0])
    if digest(canonical_json(value).encode()) != checksum:
        raise ValueError("Benchmark metadata checksum mismatch")
    return value


def set_meta(db: sqlite3.Connection, key: str, value: dict) -> None:
    checksum = digest(canonical_json(value).encode())
    db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, canonical_json([value, checksum])))


def snapshot(db: sqlite3.Connection) -> tuple[dict, list[dict]]:
    meta = get_meta(db, "run")
    rows = records(db)
    plan = [r["plan"] for r in sorted(rows, key=lambda r: r["plan"]["id"])]
    if digest(canonical_json(plan).encode()) != meta["plan_sha256"]:
        raise ValueError("Missing or unexpected planned observation")
    return meta, rows
