#!/usr/bin/env python3
"""Build the Pi-only source runtime; no build tool or GUI is needed on the Pi."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def build_bundle(destination: Path) -> Path:
    files = {}
    for source in (ROOT / "boat").glob("*.py"):
        files[f"boat/{source.name}"] = source
    for source in (ROOT / "boat/pi/onboard").glob("*.py"):
        if not source.name.startswith("test_"):
            files[f"onboard/{source.name}"] = source
    for name in ("codec.py", "arsem.xml", "gen/arsem_standalone.xml"):
        files[f"protocol/{name}"] = ROOT / "protocol" / name
    files.update({
        "endsem.toml": ROOT / "boat/pi/onboard/config.endsem.toml",
        "requirements.txt": ROOT / "boat/pi/onboard/requirements.txt",
        "onboard.toml": ROOT / "boat/pi/onboard/config.pi-zero.toml",
        "README.md": ROOT / "docs/pi-zero-quickstart.md",
    })
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(destination, "w:gz") as archive:
        for name, source in sorted(files.items()):
            archive.add(source, arcname=f"arsem-pi/{name}", recursive=False)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix(destination.suffix + ".sha256").write_text(
        f"{digest}  {destination.name}\n", encoding="utf-8")
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/arsem-pi.tar.gz")
    args = parser.parse_args()
    print(build_bundle(args.output.resolve()))


if __name__ == "__main__":
    main()
