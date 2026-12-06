"""Verify built wheel imports and CLI execution away from checkout root."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> None:
    wheel = max(Path("dist").glob("*.whl"), key=lambda p: p.stat().st_mtime).resolve()
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        package = folder / "package"
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--no-deps",
                "--no-index",
                "--target",
                str(package),
                str(wheel),
            ],
            check=True,
        )
        env = dict(os.environ, PYTHONPATH=str(package))
        code = "import xai_vision, pathlib; assert pathlib.Path(xai_vision.__file__).resolve().is_relative_to(pathlib.Path('package').resolve()); from xai_vision.cli import generate; generate(pathlib.Path('data'))"
        subprocess.run([sys.executable, "-c", code], cwd=folder, env=env, check=True)
        (folder / "config.json").write_text(
            '{"dataset":"data/manifest.json","output":"run","model":{"id":"mock-left-red"}}'
        )
        subprocess.run(
            [sys.executable, "-m", "xai_vision.cli", "run", "--config", "config.json"],
            cwd=folder,
            env=env,
            check=True,
        )
        assert (folder / "run/shapes/evaluation.json").is_file()
        subprocess.run(
            [sys.executable, "-m", "xai_vision.cli", "multimodal", "--output", "multimodal"],
            cwd=folder,
            env=env,
            check=True,
        )
        assert (folder / "multimodal/report.html").is_file()
        (folder / "m3.json").write_text(
            '{"protocol":"controlled-evidence-1.0","selection":"pilot","repeat_count":1}'
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "xai_vision.cli",
                "multimodal",
                "--config",
                "m3.json",
                "--output",
                "m3",
            ],
            cwd=folder,
            env=env,
            check=True,
        )
        assert (folder / "m3/report.html").is_file()
        export = Path("docs/assets/m3/observations.csv").resolve()
        output = subprocess.check_output(
            [
                sys.executable,
                "-m",
                "xai_vision.cli",
                "reliability-report",
                "--observations",
                str(export),
            ],
            cwd=folder,
            env=env,
        )
        assert json.loads(output)["primary_provider_contrasts"][0]["contrast"]["denominator"] == 41
        manifest = Path("benchmarks/cma-vessel-v1/manifest.json").resolve()
        benchmark = [
            sys.executable,
            "-m",
            "xai_vision.cli",
            "benchmark",
            "--manifest",
            str(manifest),
            "--database",
            "museum.sqlite",
        ]
        for limit, new in ((2, 2), (100, 98), (100, 0)):
            result = subprocess.check_output(
                [*benchmark, "--max-new", str(limit)], cwd=folder, env=env
            )
            assert json.loads(result)["new_attempts"] == new
        subprocess.run(
            [
                sys.executable,
                "-m",
                "xai_vision.cli",
                "benchmark-export",
                "--database",
                "museum.sqlite",
                "--output",
                "museum-export",
            ],
            cwd=folder,
            env=env,
            check=True,
        )
        assert (folder / "museum-export/checksums.json").is_file()
        print("Installed classifier and M2–M5 CLI checks passed outside checkout")


if __name__ == "__main__":
    main()
