"""Explicit F1.1 audit. Run from repository root; writes only to an unused scratch root."""
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

pilot = Path("results/pilot/s7-rc1")
scratch = Path(sys.argv[1])
scratch.mkdir(parents=True)
def csv_rows(name):
    with (pilot / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))
recovery = csv_rows("evaluation/recovery.csv")
claims = []
for claim in csv_rows("claims.csv"):
    if claim["metric"] not in {"recovery_requests", "recovered_runs", "censored_runs",
                               "unavailable_runs", "recovery_rate", "conditional_median"}:
        continue
    group = [r for r in recovery if all(r[k] == claim[k] for k in ("scenario_id", "layer", "policy"))]
    paths = json.loads(claim["source_artifact_paths"])
    ids = json.loads(claim["source_run_ids"])
    controls = sorted({r["control_path"] for r in group if r["control_path"]})
    required_ids = [Path(p).with_suffix("").relative_to(Path("raw") / claim["layer"]).as_posix()
                    for p in controls]
    claims.append(dict(claim=claim["claim_id"], metric=claim["metric"], scan=claim["scan_fraction"],
                       statistic=claim["statistic"], value=claim["value"], sample_count=claim["sample_count"],
                       paths=paths, run_ids=ids, missing_controls=sorted(set(controls)-set(paths)),
                       missing_control_ids=sorted(set(required_ids)-set(ids)),
                       runs=[{k:r[k] for k in ("repeat","raw_path","control_path","status","recovery_requests")}
                             for r in group]))
def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}
before = hashes(pilot)
cases = ["baseline","missing_mapping","missing_png","missing_svg","missing_receipt",
         "duplicate_mapping","wrong_name","wrong_layer","modified_values","corrupt_png",
         "broken_claim","stale_table","invalid_raw_digest","invalid_receipt_digest",
         "removed_derivatives","explicit_raw_inspect"]
def save(path, value):
    path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8",newline="\n")
def exercise(case):
    root=scratch/case
    shutil.copytree(pilot,root)
    mapping=root/"figures/plot_data.json"
    receipt=root/"manifests/evaluation.json"
    if case in {"missing_mapping","explicit_raw_inspect"}: mapping.unlink()
    if case in {"missing_png","corrupt_png"}:
        p=sorted((root/"figures").glob("*.png"))[0]
        if case=="missing_png": p.unlink()
        else: p.write_bytes(b"invalid PNG")
    if case=="missing_svg": sorted((root/"figures").glob("*.svg"))[0].unlink()
    if case=="missing_receipt": receipt.unlink()
    if case in {"duplicate_mapping","wrong_name","wrong_layer","modified_values"}:
        m=json.loads(mapping.read_bytes())
        if case=="duplicate_mapping": m["figures"].append(m["figures"][0])
        if case=="wrong_name": m["figures"][0]["figure"]="wrong"
        if case=="wrong_layer": m["figures"][0]["layer"]="wrong"
        if case=="modified_values":
            first=m["figures"][0]
            for k in first.keys()-{"figure","layer"}: first[k]=["invalid point data"]
        save(mapping,m)
    if case=="broken_claim":
        for f in [root/"claims.csv",root/"evaluation/claims.csv"]:
            b=f.read_bytes();assert b"figures/plot_data.json" in b
            f.write_bytes(b.replace(b"figures/plot_data.json",b"figures/missing.json",1))
    if case=="stale_table":
        with (root/"evaluation/summary.csv").open("ab") as f:f.write(b"stale\n")
    if case=="invalid_raw_digest":
        p=sorted((root/"manifests").glob("run_*.json"))[0]
        row=json.loads(p.read_bytes());row["summary_sha256"]="0"*64;save(p,row)
    if case=="invalid_receipt_digest":
        row=json.loads(receipt.read_bytes());row["plot_data_sha256"]="0"*64;save(receipt,row)
    if case=="removed_derivatives":
        for name in ("summary.csv","phase_windows.csv","claims.csv"):
            (root/name).unlink()
        (root/"evaluation").rename(root/"audit-removed-tables")
        (root/"figures").rename(root/"audit-removed-figures")
    args=[sys.executable,"-m","measure","verify","--results",str(root),"--profile","development"]
    if case=="explicit_raw_inspect":
        args=[sys.executable,"-c",
              "import sys,json;from measure.verify import inspect;_,report=inspect(sys.argv[1],profile='development');print(json.dumps({k:report[k] for k in ('status','verified_runs','official_core_pass')}))",str(root)]
    start=time.monotonic()
    p=subprocess.run(args,capture_output=True,text=True,check=False)
    row=dict(case=case,argv=args,exit=p.returncode,seconds=round(time.monotonic()-start,2),
             stdout=p.stdout.strip(),stderr=p.stderr.strip())
    print(case,p.returncode,flush=True)
    return row
with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(exercise,cases))
assert before==hashes(pilot)
save(scratch/"result.json",dict(head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                              source="RC1-equivalent executable and frozen inputs", pilot_files_unchanged=len(before),
                              recovery_claims=claims, verification_cases=results))
