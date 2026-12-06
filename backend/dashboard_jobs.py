"""Single-worker local museum jobs. Only fixture adapters are constructible here."""

import json
import logging
import re
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from xai_vision.benchmark_report import export
from xai_vision.benchmark_runner import execute
from xai_vision.generative_adapters import MockGenerative
from xai_vision.generative_contracts import GenerativeModel
from xai_vision.storage import atomic_write, json_bytes, safe_child


class JobConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: Literal["mock-abstain", "mock-constant"] = "mock-abstain"


class Jobs:
    def __init__(self, root: Path, manifest: Path) -> None:
        self.root = root
        self.manifest = manifest
        self.lock = Lock()
        self.active: dict | None = None
        self.stop = Event()

    def folder(self, job_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{32}", job_id):
            raise KeyError(job_id)
        return safe_child(self.root, job_id)

    def saved(self) -> list[str]:
        if not self.root.exists():
            return []
        return sorted(
            p.name
            for p in self.root.iterdir()
            if re.fullmatch(r"[0-9a-f]{32}", p.name)
            and (self.folder(p.name) / "job.json").is_file()
        )

    def get(self, job_id: str) -> dict:
        folder = self.folder(job_id)
        with self.lock:
            if self.active and self.active["id"] == job_id:
                return self.active.copy()
            path = safe_child(folder, "job.json")
            if not path.is_file():
                raise KeyError(job_id)
            result = json.loads(path.read_bytes())
        if result["status"] in {"queued", "running", "cancelling"}:
            result.update(status="interrupted", processed=None)
        return result

    def start(self, config: JobConfig) -> dict:
        with self.lock:
            if self.active:
                raise RuntimeError("Another local job is active")
            if len(self.saved()) >= 64:
                raise RuntimeError("Local job storage is full; archive an old job directory")
            job_id = uuid4().hex
            item = dict(id=job_id, model=config.model, status="queued", processed=0, planned=100)
            folder = self.folder(job_id)
            atomic_write(folder / "job.json", json_bytes(item))
            self.stop = Event()
            self.active = item
            thread = Thread(target=self._run, args=(folder, config, item, self.stop), daemon=True)
            thread.start()
            return item.copy()

    def cancel(self, job_id: str) -> dict:
        with self.lock:
            if self.active and self.active["id"] == job_id:
                self.active["status"] = "cancelling"
                self.stop.set()
                return self.active.copy()
        return self.get(job_id)

    def _run(self, folder: Path, config: JobConfig, item: dict, stop: Event) -> None:
        def committed() -> None:
            with self.lock:
                item["processed"] += 1

        database = folder / "run.sqlite"
        state = "failed"
        adapter = MockGenerative(GenerativeModel(model=config.model))
        try:
            with self.lock:
                if not stop.is_set():
                    item["status"] = "running"
            try:
                run = execute(
                    self.manifest,
                    database,
                    adapter,
                    cancelled=stop.is_set,
                    mock_interval_seconds=0.1,
                    on_commit=committed,
                )
                terminal = run["status"]
            except KeyboardInterrupt:
                if not stop.is_set():
                    raise
                terminal = "cancelled"
            export(database, folder / "snapshot")
            state = terminal
        except (OSError, ValueError, RuntimeError) as exc:
            logging.getLogger(__name__).error("Local benchmark job failed (%s)", type(exc).__name__)
        finally:
            adapter.close()
            with self.lock:
                item["status"] = state
                try:
                    atomic_write(folder / "job.json", json_bytes(item))
                finally:
                    self.active = None
