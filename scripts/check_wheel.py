"""Install both distributions into separate clean venvs and exercise the offline CLI examples."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]


def verify(artifact: Path, folder: Path, requirements: Path) -> None:
    started = time.monotonic()
    venv = folder / "venv"
    subprocess.run(["uv", "venv", "--python", sys.executable, venv], check=True)
    bin_dir = venv / ("Scripts" if os.name == "nt" else "bin")
    python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            python,
            "--require-hashes",
            "--only-binary",
            ":all:",
            "-r",
            requirements,
        ],
        check=True,
    )
    subprocess.run(["uv", "pip", "install", "--python", python, "--no-deps", artifact], check=True)
    subprocess.run(["uv", "pip", "check", "--python", python], check=True)
    work = folder / "work"
    work.mkdir()
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"} and not k.endswith("API_KEY")
    }
    env["PYTHONNOUSERSITE"] = "1"
    check = (
        "import sys, pathlib, sysconfig, xai_vision; from importlib.metadata import distribution; "
        "d=distribution('xai-vision'); assert d.version == sys.argv[1]; "
        "assert pathlib.Path(xai_vision.__file__).is_relative_to(sysconfig.get_path('purelib')); "
        "assert any(e.name=='xai-vision' and e.value=='xai_vision.cli:main' for e in d.entry_points)"
    )
    subprocess.run([python, "-I", "-c", check, VERSION], check=True, cwd=work, env=env)
    command = [str(bin_dir / ("xai-vision.exe" if os.name == "nt" else "xai-vision"))]
    try:
        subprocess.run(
            [*command, "--help"], check=True, cwd=work, env=env, stdout=subprocess.DEVNULL
        )
    except OSError as exc:
        if getattr(exc, "winerror", None) not in (1260, 4551):
            raise
        command = [str(python), "-I", "-m", "xai_vision.cli"]
        print(
            "Windows Application Control blocked the launcher; verified module invocation below.",
            flush=True,
        )

    def cli(*args: str | Path) -> str:
        print("CLI", *args, flush=True)
        return subprocess.check_output([*command, *args], text=True, cwd=work, env=env, timeout=300)

    shutil.copytree(ROOT / "examples", work / "examples")
    cli("generate", "--output", "data/demo")
    cli("run", "--config", "examples/mock.json")
    assert (work / "results/mock-demo/shapes/evaluation.json").is_file()
    cli("multimodal", "--output", "results/m2-mock")
    cli("multimodal-report", "--run", "results/m2-mock")
    assert (work / "results/m2-mock/report.html").is_file()
    cli("multimodal", "--config", "examples/m3-mock.json")
    assert (work / "results/m3-mock/report.html").is_file()
    for config in sorted((work / "examples").glob("m*-*.json")):
        if config.name != "m3-mock.json":
            cli("multimodal", "--config", config, "--dry-run")
    report = json.loads(
        cli("reliability-report", "--observations", ROOT / "docs/assets/m3/observations.csv")
    )
    assert report["primary_provider_contrasts"][0]["contrast"]["denominator"] == 41
    benchmark = [
        "benchmark",
        "--manifest",
        ROOT / "benchmarks/cma-vessel-v1/manifest.json",
        "--database",
        "museum.sqlite",
    ]
    for limit, expected in [(2, 2), (100, 98), (100, 0)]:
        assert json.loads(cli(*benchmark, "--max-new", str(limit)))["new_attempts"] == expected
    cli("benchmark-export", "--database", "museum.sqlite", "--output", "museum-export")
    assert (work / "museum-export/checksums.json").is_file()
    saved = ROOT / "docs/assets/m5"
    paired = json.loads(cli("benchmark-compare", saved / "gemini", saved / "groq"))
    assert [
        (g["first_minus_second"]["denominator"], g["first_minus_second"]["candidates"])
        for g in paired["paired"]
    ] == [(7, 10), (10, 10), (24, 40), (40, 40)]
    print(
        f"PASS {artifact.name} | {platform.platform()} | CPython {platform.python_version()} | {time.monotonic() - started:.1f}s",
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    folder = parser.parse_args().dist.resolve()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        requirements = work / "requirements.txt"
        subprocess.run(
            [
                "uv",
                "export",
                "--locked",
                "--no-dev",
                "--no-emit-project",
                "--format",
                "requirements-txt",
                "--output-file",
                requirements,
            ],
            cwd=ROOT,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        for suffix in ("-py3-none-any.whl", ".tar.gz"):
            artifact = folder / f"xai_vision-{VERSION}{suffix}"
            verify(artifact, work / artifact.name, requirements)


if __name__ == "__main__":
    main()
