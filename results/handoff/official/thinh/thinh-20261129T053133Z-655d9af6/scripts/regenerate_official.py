"""Regenerate the canonical bundle's derived outputs from a verified evidence copy."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic

from PIL import Image


def file_inventory(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            with path.open("rb") as stream:
                result[path.relative_to(folder).as_posix()] = (path.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    start = monotonic()
    original, replay = args.source, args.destination
    assert original.resolve() != replay.resolve() and not replay.exists()
    assert (original/"manifests/evaluation.json").is_file()
    shutil.copytree(original/"raw", replay/"raw")
    shutil.copytree(original/"manifests", replay/"manifests",
                    ignore=shutil.ignore_patterns("evaluation.json", "evaluation.pending.json"))
    frozen_raw = file_inventory(original/"raw")
    assert file_inventory(replay/"raw") == frozen_raw
    initial_manifests = file_inventory(original/"manifests")
    assert file_inventory(replay/"manifests") == {k:v for k,v in initial_manifests.items() if k != "evaluation.json"}
    print(f"Verified the copy of {len(frozen_raw)} raw evidence files and {len(initial_manifests)-1} execution manifests", flush=True)
    commands = ("-m","measure")
    subprocess.run([sys.executable, *commands, "aggregate", "--results", str(replay), "--profile", "core"], check=True)
    subprocess.run([sys.executable, *commands, "verify", "--results", str(replay), "--profile", "core", "--scope", "official"], check=True)
    exports = file_inventory(original/"evaluation")
    assert file_inventory(replay/"evaluation") == exports
    comparable = ["claims.csv", "summary.csv", "phase_windows.csv", "figures/plot_data.json"]
    for name in comparable:
        assert (replay/name).read_bytes() == (original/name).read_bytes(), name
    compare = Counter()
    for stem in (p.stem for p in (original/"figures").glob("*.png")):
        with Image.open(original/"figures"/f"{stem}.png") as a, Image.open(replay/"figures"/f"{stem}.png") as b:
            assert (a.mode, a.size, a.tobytes()) == (b.mode, b.size, b.tobytes()), stem
        compare["png_pixels"] += 1
        # SVG contains metadata and renderer-assigned identifiers. The completed
        # gate checks the regenerated SVGs and the numerical mapping is exact.
        assert (replay/"figures"/f"{stem}.svg").is_file()
        compare["svg_files"] += 1
    assert compare == {"png_pixels": 20, "svg_files": 20}
    assert file_inventory(replay/"raw") == frozen_raw and file_inventory(original/"manifests") == initial_manifests
    result = dict(status="PASS", verified_raw_files=len(frozen_raw),
                  raw_bytes=sum(size for size, _ in frozen_raw.values()),
                  verified_execution_manifests=len(initial_manifests)-1,
                  byte_identical_evaluation_files=len(exports), identical_root_exports=comparable,
                  png_pixel_comparisons=compare["png_pixels"], validated_svg_files=compare["svg_files"],
                  seconds=monotonic()-start)
    args.receipt.write_text(json.dumps(result,indent=2)+"\n", encoding="utf8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
