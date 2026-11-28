"""Actual lossless compression/ZIP feasibility on fixed S3 and S5 development files."""
import gzip
import hashlib
import json
from pathlib import Path
import time
import xml.etree.ElementTree as ET
import zipfile

from cachepol.evidence import inventory
from cachepol.storage import write_json

ROOT = Path(__file__).resolve().parents[2]
cases = [json.loads(p.attrib["value"]) for p in ET.parse(ROOT/"docs/s5/final.xml").getroot().iter("property")
         if p.attrib.get("name") == "full_db_parity"]
assert len(cases) == 4
db = next(c for c in cases if c["scenario_id"].endswith("s25") and c["policy"] == "lru_all")
db_bundle = ROOT/db["output_path"] / "http/raw/db/cluster052-db-c05-s25/lru_all/run_1"
sim_bundle = ROOT/"data/s3-development/smoke-01/raw/sim/cluster052-sim-c05-s25/lru_all/run_1"
sources = {"s3-requests": sim_bundle/"requests.jsonl.gz", "s3-events": sim_bundle/"events.jsonl.gz",
           "s5-requests": db_bundle/"requests.jsonl.gz", "s5-outcomes": db_bundle/"outcomes.jsonl.gz"}
out = ROOT/"data/s5-development/storage-02"
out.mkdir()
measurements = []
for name, source in sources.items():
    original = inventory(source)
    target = out/f"{name}.jsonl.gz"
    started = time.perf_counter()
    with gzip.open(source, "rb") as logical, target.open("xb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=1, mtime=0) as compressed:
            while chunk := logical.read(1024*1024): compressed.write(chunk)
    pipeline_s = time.perf_counter()-started
    started = time.perf_counter()
    digest, length = hashlib.sha256(), 0
    with gzip.open(target, "rb") as logical:
        while chunk := logical.read(1024*1024):
            digest.update(chunk)
            length += len(chunk)
    decompression_s = time.perf_counter()-started
    assert digest.hexdigest() == original["logical_sha256"] and length == original["logical_bytes"]
    measured = inventory(target)
    assert measured["records"] == original["records"]
    measurements.append(dict(name=name, source=source.relative_to(ROOT).as_posix(),
                             logical_bytes=length, original_stored_bytes=original["stored_bytes"],
                             recompressed_bytes=target.stat().st_size,
                             logical_sha256=digest.hexdigest(), stored_fraction=target.stat().st_size/length,
                             logical_to_stored_ratio=length/target.stat().st_size,
                             compression_pipeline_s=pipeline_s, decompression_s=decompression_s,
                             records=measured["records"], round_trip="PASS"))
archive = out/"sample.zip"
started = time.perf_counter()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_STORED, allowZip64=True) as zipped:
    for name in sources: zipped.write(out/f"{name}.jsonl.gz", arcname=f"{name}.jsonl.gz")
zip_s = time.perf_counter()-started
with zipfile.ZipFile(archive) as zipped:
    assert zipped.testzip() is None
    for name in sources:
        digest = hashlib.sha256()
        with zipped.open(f"{name}.jsonl.gz") as member:
            while chunk := member.read(1024*1024): digest.update(chunk)
        assert digest.hexdigest() == inventory(out/f"{name}.jsonl.gz")["stored_sha256"]
s3 = json.loads((ROOT/"docs/s3/development_smoke.json").read_text())
db_stored = 5*sum(c["raw_bytes"] for c in cases)
db_logical = 5*sum(c["logical_bytes"] for c in cases)
sim_stored = s3["full_matrix_estimate_only"]["estimated_raw_bytes"]
sim_ratio = sum(m["logical_bytes"] for m in measurements if m["name"].startswith("s3-"))/sum(m["original_stored_bytes"] for m in measurements if m["name"].startswith("s3-"))
report = dict(stage="S5", evidence_class="DEVELOPMENT_ONLY", storage_version=1, measurements=measurements,
              method="compression_pipeline_s includes reading/decompressing the original gzip and recompressing; decompression_s hashes the whole decompressed result",
              zip=dict(bytes=archive.stat().st_size, elapsed_s=zip_s, stored_members_bytes=sum((out/f"{n}.jsonl.gz").stat().st_size for n in sources), round_trip="PASS", zip64_enabled=True),
              estimate=dict(sim_stored_bytes_s3=sim_stored, sim_logical_bytes_extrapolated=sim_stored*sim_ratio,
                            db_stored_bytes=db_stored, db_logical_bytes=db_logical,
                            total_stored_bytes=sim_stored+db_stored,
                            db_runtime_s=5*sum(c["elapsed_run_s"] for c in cases),
                            caveat="DB five times all four development condition/policy observations. SIM uses historical three-policy stored estimate and one fixed-condition logical/stored ratio; S5 audit overhead measured separately by development CLI."))
write_json(ROOT/"docs/s5/storage.json", report)
write_json(ROOT/"docs/s5/parity.json", dict(evidence_class="DEVELOPMENT_ONLY", cases=cases, verdict="PASS"))
print(json.dumps(report, indent=2))
