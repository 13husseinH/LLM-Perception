"""Check the contents and license metadata of both Python distributions."""

import argparse
import hashlib
import stat
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from email import message_from_bytes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
STEM = f"xai_vision-{PROJECT['version']}"


def check_members(contents: dict[str, bytes], sources: dict[str, Path], metadata: set[str]) -> None:
    wanted = sources.keys() | metadata
    if contents.keys() != wanted:
        raise ValueError(
            f"Unexpected or missing archive members: {sorted(contents.keys() ^ wanted)}"
        )
    for name, path in sources.items():
        if contents[name] != path.read_bytes():
            raise ValueError(f"Source or license bytes differ: {name}")


def check_metadata(payload: bytes) -> None:
    fields = message_from_bytes(payload)
    if (
        fields["Name"],
        fields["Version"],
        fields["License-Expression"],
        fields.get_all("License-File"),
    ) != (PROJECT["name"], PROJECT["version"], PROJECT["license"], ["LICENSE"]):
        raise ValueError("Incorrect package or license metadata")


def scan_payloads(contents: dict[str, bytes], scanner: str) -> None:
    # Every member name has already passed the exact archive allowlist.
    with tempfile.TemporaryDirectory() as temporary:
        for name, data in contents.items():
            destination = Path(temporary) / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        subprocess.run([scanner, "dir", "--no-banner", "--redact", temporary], check=True)


def audit(folder: Path, scanner: str | None) -> None:
    tracked = subprocess.check_output(
        ["git", "ls-files", "--", "src/xai_vision/*.py"], cwd=ROOT, text=True
    ).splitlines()
    if not tracked:
        raise ValueError("No tracked package source found")
    package = {name: ROOT / name for name in tracked}
    wheel = folder / f"{STEM}-py3-none-any.whl"
    source = folder / f"{STEM}.tar.gz"
    info = f"{STEM}.dist-info/"
    with zipfile.ZipFile(wheel) as archive:
        members = {}
        for entry in archive.infolist():
            if entry.filename in members or stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("Unexpected duplicate or linked wheel member")
            members[entry.filename] = archive.read(entry)
        files = {name.removeprefix("src/"): path for name, path in package.items()}
        files[info + "licenses/LICENSE"] = ROOT / "LICENSE"
        check_members(
            members,
            files,
            {
                info + n
                for n in ("METADATA", "RECORD", "WHEEL", "entry_points.txt", "top_level.txt")
            },
        )
        check_metadata(members[info + "METADATA"])
        if scanner:
            scan_payloads(members, scanner)
    with tarfile.open(source) as archive:
        members = {}
        for item in archive:
            if item.isdir():
                if item.name not in {
                    STEM,
                    STEM + "/src",
                    STEM + "/src/xai_vision",
                    STEM + "/src/xai_vision.egg-info",
                }:
                    raise ValueError("Unexpected source archive directory")
                continue
            name = item.name.removeprefix(STEM + "/")
            if name == item.name or name in members or not item.isfile():
                raise ValueError("Unexpected source archive member")
            members[name] = archive.extractfile(item).read()
        files = package | {
            n: ROOT / n
            for n in (
                "pyproject.toml",
                "README.md",
                "LICENSE",
                "CHANGELOG.md",
                "CITATION.cff",
                "MANIFEST.in",
            )
        }
        egg = "src/xai_vision.egg-info/"
        metadata = {"PKG-INFO", "setup.cfg"} | {
            egg + n
            for n in (
                "PKG-INFO",
                "SOURCES.txt",
                "entry_points.txt",
                "requires.txt",
                "top_level.txt",
                "dependency_links.txt",
            )
        }
        check_members(members, files, metadata)
        check_metadata(members["PKG-INFO"])
        check_metadata(members[egg + "PKG-INFO"])
        if scanner:
            scan_payloads(members, scanner)
    for artifact in (wheel, source):
        payload = artifact.read_bytes()
        print(artifact.name, len(payload), hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument("--gitleaks", help="Scan the verified, decompressed payloads with Gitleaks")
    args = parser.parse_args()
    audit(args.dist, args.gitleaks)
