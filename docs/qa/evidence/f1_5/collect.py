"""Collect and verify F1.5 receipts from the local clean validation checkout."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path.cwd()
CLONE = Path(sys.argv[1]).resolve()
DEV = CLONE / "data/s7-development"
QA = ROOT / "docs/qa/evidence/f1_5"
LOCAL = ROOT / "data/s7-development/f15"
PILOT = DEV / "f15 accepted pilot"
CANDIDATE = "d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6"
RC1 = "132ccb00fdb5b8e23de74c6311f6d23aada715b0"


def git(*args, cwd=CLONE):
    return subprocess.check_output(["git", *args], cwd=cwd)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def save(name, data):
    (QA / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def inventory(root):
    return {p.relative_to(root).as_posix(): {"bytes": p.stat().st_size, "sha256": file_sha(p)}
            for p in sorted(root.rglob("*")) if p.is_file()}


def stable_svg(path):
    text = re.sub(r"<dc:date>[^<]*</dc:date>", "<dc:date/>", path.read_text(encoding="utf-8"))
    names = {}
    return re.sub(r'(?<=[#"])[mp][0-9a-f]{10}(?=["\)])',
                  lambda match: names.setdefault(match[0], f"generated{len(names)}"), text)


def prior_and_plan():
    q = ROOT / "docs/qa/evidence"
    older = read(q / "f1_4/manifest.json")
    for name, record in older.items():
        assert file_sha(q / "f1_4" / name) == record["sha256"], name
    rc1 = inventory(CLONE / "results/pilot/s7-rc1")
    assert len(rc1) == 142
    for rel, item in rc1.items():
        assert item["sha256"] == sha(git("show", f"{RC1}:results/pilot/s7-rc1/{rel}")), rel
    save("historical-rc1-sha256.json", rc1)
    tested = read(q / "f1_4/identity.json")["source_hashes"]
    mismatches = {}
    for rel, reference in tested.items():
        checkout = CLONE / rel
        expected = git("show", f"{CANDIDATE}:{rel}")
        assert checkout.read_bytes().replace(b"\r\n", b"\n") == expected, rel
        assert sha(expected) == reference or (
            (ROOT / rel).read_bytes().replace(b"\r\n", b"\n") == expected
            and file_sha(ROOT / rel) == reference), rel
        if file_sha(checkout) != reference:
            mismatches[rel] = dict(f14=reference, candidate=file_sha(checkout))
    refs = ("751a9bf5", "a79231bc")
    for ref in refs:
        subprocess.run(["git", "merge-base", "--is-ancestor", ref, CANDIDATE], check=True, cwd=CLONE)
    frozen = ["src", "data", "requirements.lock", "requirements.in", "measure/scenarios.json",
              "docs/schemas", "docs/CONTRACT.md", "docs/CONTRACT_DECISIONS.md",
              "docs/EXPERIMENT_PROTOCOL.md", "docker-compose.yml", "results"]
    assert not git("diff", "--name-only", RC1, CANDIDATE, "--", *frozen)
    for reviewer, ref in zip(("hau", "thinh"), refs):
        assert not git("diff", "--name-only", ref, CANDIDATE, "--", f"reviews/{reviewer}")
    plan = json.loads((DEV / "f15-core-dryrun.txt").read_text(encoding="utf-8-sig"))
    assert (DEV / "f15-core-dryrun.txt").read_bytes() == (DEV / "f15-core-dryrun-repeat.txt").read_bytes()
    runs = plan["runs"]
    expected = set()
    cfg = read(CLONE / "measure/scenarios.json")
    index = {d["scenario_id"]: d for d in read(CLONE / "data/scenarios.json")["descriptors"]}
    for layer in ("sim", "db"):
        sec = cfg[layer]
        for trace, cap, scan, policy, repeat in itertools.product(
                sec["trace_ids"], sec.get("capacity_fractions", cfg["capacity_fractions"]),
                sec.get("scan_fractions", cfg["scan_fractions"]), sec["policies"], range(1, 6)):
            scenario = f"{trace}-{layer}-c{round(100*cap):02d}-s{round(100*scan):02d}"
            expected.add((scenario, layer, policy, repeat))
    observed = {(r["scenario_id"], r["layer"], r["policy"], r["repeat"]) for r in runs}
    assert observed == expected and len(expected) == len(runs) == 380
    requests = Counter()
    blocks = defaultdict(list)
    for order, run in enumerate(runs):
        layer = run["layer"]
        desc = index[run["scenario_id"]]
        assert run["order"] == order and layer == ("sim" if order < 360 else "db")
        assert run["workload_sha256"] == desc["workload_sha256"]
        assert run["request_count"] == sum(cfg[layer]["phase_lengths"].values())
        requests[layer] += run["request_count"]
        blocks[run["paired_block"]].append(run)
    assert requests == {"sim": 21600000, "db": 240000}
    for rows in blocks.values():
        first, second = rows[:2]
        assert {first["policy"], second["policy"]} == {"lru_all", "lru_twohit"}
        assert second["order"] == first["order"] + 1
        assert len({(r["workload_sha256"], r["budget_bytes"]) for r in rows}) == 1
        assert len(rows) == 2 or (rows[2]["policy"], rows[2]["order"]) == ("lfu_all", second["order"] + 1)
    save("core-dry-run.json", plan)
    save("preflight.json", dict(candidate=CANDIDATE, rc1=RC1, historical_rc1_files=len(rc1),
         prior_receipts_verified=len(older), f14_equivalence_files=len(tested),
         line_ending_differences=mismatches, frozen_paths=frozen, core_requests=requests,
         core_plan_sha256=sha(canonical(plan)), paired_blocks=len(blocks), repeat_dry_run_identical=True,
         post_f14_changed_files=git("diff", "--name-only", "92417c1", CANDIDATE).decode().splitlines()))
    prepared = read(DEV / "f15-prepared-audit.json")
    prior_prepared = read(q / "f1_3/prepared.json")
    for name in ("raw", "p02", "normalized_bases", "budgets", "workloads", "matched_controls"):
        assert prepared[name] == prior_prepared[name], name
    shutil.copyfile(DEV / "f15-prepared-audit.json", QA / "input-audit.json")
    installed = (DEV / "data-lock-installed.txt").read_text(encoding="utf-8-sig").splitlines()
    locked = [line for line in (CLONE / "requirements.lock").read_text().splitlines() if "==" in line]
    assert len(locked) == 47 and {x.lower() for x in locked} <= {x.lower() for x in installed}
    save("dependencies.json", dict(lock_entries=sorted(locked), installed=installed,
                                 lock_sha256=file_sha(CLONE / "requirements.lock")))


def test_receipt(stem):
    tree = ET.parse(DEV / f"f15-{stem}.xml")
    suite = tree.getroot()[0]
    suite.attrib.pop("hostname", None)
    stats = {key: int(suite.get(key)) for key in ("tests", "errors", "failures", "skipped")}
    assert stats == dict(tests=874 if stem == "full" else 15, errors=0, failures=0, skipped=0)
    stats["junit_seconds"] = float(suite.get("time"))
    stats["modules"] = dict(Counter(node.get("classname") for node in suite.findall("testcase")))
    log = (DEV / f"f15-{stem}{'-final' if stem == 'oracle' else ''}.txt").read_text(encoding="utf-8-sig")
    log = log.replace(str(CLONE), "<fresh-clone>")
    (QA / f"{stem}-pytest.txt").write_text(log, encoding="utf-8", newline="\n")
    tree.write(QA / f"{stem}-junit.xml", encoding="utf-8")
    return stats


def elapsed(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def final():
    prior_and_plan()
    actual_tests = {name: test_receipt(name) for name in ("full", "oracle")}
    save("regression.json", actual_tests)
    commands = [json.loads(line) for line in (DEV / "f15-final-commands.jsonl").read_text(
        encoding="utf-8-sig").splitlines() if line.strip()]
    for command in commands:
        command["command"] = [arg.replace(ROOT.as_posix(), "<primary>") for arg in command["command"]]
    save("commands.json", commands)
    for name in ("verify-raw", "verify-completed", "verify-official-reject", "verify-repeat"):
        text = (DEV / f"f15-{name}.txt").read_text(encoding="utf-8-sig")
        (QA / f"{name}.txt").write_text(text, encoding="utf-8", newline="\n")
    exp = read(PILOT / "manifests/experiment.json")
    env = exp["environment"]
    assert env["commit"] == CANDIDATE and env["code_worktree_dirty"] is False
    assert all(file_sha(CLONE / p) == digest for p, digest in env["source_sha256"].items())
    assert not git("status", "--porcelain")
    save("identity.json", dict(pilot=env, source_fingerprint=sha(canonical(env["source_sha256"])),
         plan_sha256=exp["plan_sha256"], candidate=CANDIDATE,
         clone_history=git("rev-parse", "--is-shallow-repository").decode().strip(),
         candidate_tree=git("rev-parse", "HEAD^{tree}").decode().strip(),
         clone_origin=git("remote", "get-url", "origin").decode().strip()))
    parity = read(DEV / "f15-accepted-parity.json")
    save("db-parity.json", parity)
    save("postgres.json", read(DEV / "f15-db-audit.txt"))
    smoke = read(DEV / "f15 accepted smoke/smoke.json")
    save("smoke.json", smoke)
    records = lm = 0
    for meta in PILOT.glob("raw/*/*/*/run_1/storage.json"):
        for filename, entry in read(meta)["files"].items():
            lm += entry["logical_bytes"] - entry["stored_bytes"]
            if filename == "requests.jsonl.gz":
                records += entry["records"]
    receipt = read(PILOT / "manifests/evaluation.json")
    pilot_files = inventory(PILOT)
    assert len(pilot_files) == 142 and receipt["figures"] == 40 and len(receipt["artifacts"]) == 57
    assert pilot_files == read(LOCAL / "pre-verification-pilot-inventory.json")
    plans = exp["plan"]["runs"]
    assert sum(r["request_count"] for r in plans) == 288_000 and records == 288_000
    repeat = DEV / "f15 reevaluation"
    repeated = inventory(repeat)
    # Exports contain the original measurement source, including for a newly created evaluation.
    comparable = [p for p in pilot_files if p.endswith((".csv", ".md")) or p == "figures/plot_data.json"]
    raw_paths = [p for p in pilot_files if p.startswith("raw/")]
    assert all(pilot_files[p] == repeated[p] for p in comparable + raw_paths)
    pngs = [p for p in pilot_files if p.endswith(".png")]
    svgs = [p for p in pilot_files if p.endswith(".svg")]
    assert len(pngs) == len(svgs) == 20
    assert all(pilot_files[p] == repeated[p] for p in pngs)
    assert all(stable_svg(PILOT / p) == stable_svg(repeat / p) for p in svgs)
    save("pilot-files.json", pilot_files)
    save("reevaluation.json", dict(deterministic_identical=comparable, raw_files_identical=len(raw_paths),
         repeat_bytes=sum(x["bytes"] for x in repeated.values()),
         identical_pngs=len(pngs), svg_equivalent_after_date_and_generated_id_normalization=len(svgs),
         receipt_equal=pilot_files["manifests/evaluation.json"] == repeated["manifests/evaluation.json"]))
    receipts = [read(PILOT / f"manifests/run_{i:03}.json") for i in range(8)]
    durations = Counter()
    decisions = []
    previous_end = exp["started_utc"]
    for plan, run in zip(plans, receipts):
        summary = read(PILOT / run["summary"])
        all_phases = summary["phase_summaries"].values()
        row = dict(run_id=run["run_id"], layer=plan["layer"],
                   decisions=sum(p["request_count"] for p in all_phases),
                   hits=sum(p["hits"] for p in all_phases),
                   misses=sum(p["misses"] for p in all_phases),
                   measured_wall_seconds=summary["measured_wall_s"])
        if plan["layer"] == "db":
            statement_data = read((PILOT / run["summary"]).with_suffix("") / "sql.json")
            measured = sum(statement_data[phase]["calls_delta"] for phase in ("pre", "scan", "post"))
            row.update(pg_selects_measured=measured,
                       pg_selects_all=measured + statement_data["warmup"]["calls_delta"])
            assert row["pg_selects_all"] == row["misses"]
        decisions.append(row)
        durations[plan["layer"]] += elapsed(previous_end, run["ended_utc"])
        previous_end = run["ended_utc"]
    setup = [read(p) for p in sorted(PILOT.glob("raw/db/*/*/run_1/database_setup.json"))]
    assert sorted(x["seed"]["inserted_rows"] for x in setup) == [0, 0, 0, 6896]
    assert all(x["seed"]["total_rows"] == x["seed"]["verified_rows"] == 6896 for x in setup)
    with (PILOT / "claims.csv").open(encoding="utf-8", newline="") as stream:
        claim_count = sum(1 for _ in csv.DictReader(stream))
    mapping_count = len(read(PILOT / "figures/plot_data.json")["figures"])
    save("pilot-summary.json", dict(records=records, purpose=exp["purpose"], runs=plans,
         execution=read(PILOT / "manifests/execution.json"), raw_sha256=receipt["raw_sha256"],
         figures=receipt["figures"], receipt_artifacts=len(receipt["artifacts"]),
         mapping_count=mapping_count, claim_count=claim_count, database_setup=setup, decisions=decisions))
    LOCAL.mkdir(parents=True, exist_ok=True)
    dest = LOCAL / "final-pilot"
    shutil.copytree(PILOT, dest, dirs_exist_ok=True)
    assert inventory(dest) == pilot_files
    for name in ("f15-full.xml", "f15-full.txt", "f15-oracle.xml", "f15-oracle-final.txt",
                 "f15-pilot-final.txt", "f15-pilot-console.txt", "f15-development-fixture.txt"):
        shutil.copyfile(DEV / name, LOCAL / name)
    regenerated = LOCAL / "reevaluation-derived"
    for rel in (set(repeated) - set(raw_paths)):
        target = regenerated / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repeat / rel, target)
    assert inventory(regenerated) == {p: repeated[p] for p in repeated if p not in raw_paths}
    for name, original in (
            ("regression-pilot", DEV / "f15 final pilot"),
            ("final-smoke", DEV / "f15 accepted smoke"),
            ("development-fixture", CLONE / "data/s5-development/execution-02"),
    ):
        retained = LOCAL / name
        shutil.copytree(original, retained, dirs_exist_ok=True)
        assert inventory(original) == inventory(retained)
    archive = LOCAL / "pilot-zip64-roundtrip.zip"
    with zipfile.ZipFile(archive, "w", allowZip64=True) as bundle:
        for rel in pilot_files:
            with (dest / rel).open("rb") as source, bundle.open(rel, "w", force_zip64=True) as target:
                shutil.copyfileobj(source, target)
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None and set(bundle.namelist()) == set(pilot_files)
        assert all(sha(bundle.read(p)) == item["sha256"] for p, item in pilot_files.items())
    by_layer = {layer: sum(pilot_files[p]["bytes"] for p in raw_paths if p.startswith(f"raw/{layer}/"))
                for layer in ("sim", "db")}
    raw = sum(by_layer.values())
    logical = raw + lm
    total = sum(item["bytes"] for item in pilot_files.values())
    projected_raw = by_layer["sim"] * 90 + by_layer["db"] * 5
    projected_derived = round((total - raw) * 380 / 8)
    git_bytes = sum(p.stat().st_size for p in (ROOT / ".git").rglob("*") if p.is_file())
    tracked_bytes = sum((ROOT / p).stat().st_size for p in
                        git("ls-files", "-z", cwd=ROOT).decode().split("\0") if p)
    core_run_s = 90 * durations["sim"] + 5 * durations["db"]
    read_s = next(c["seconds"] for c in commands if c["name"] == "verify-raw")
    save("storage.json", dict(raw_bytes=raw, raw_by_layer=by_layer, logical_raw_bytes=logical,
         gzip_bytes=sum(pilot_files[p]["bytes"] for p in raw_paths if p.endswith(".gz")),
         derived_bytes=total-raw, pilot_bytes=total, git_bytes=git_bytes, tracked_bytes=tracked_bytes,
         free_bytes=shutil.disk_usage(ROOT).free, largest_raw_bytes=max(pilot_files[p]["bytes"] for p in raw_paths),
         projected_core_raw_bytes=projected_raw, projected_derived_bytes=projected_derived,
         projected_zip_bytes=2*(projected_raw+projected_derived)+git_bytes+tracked_bytes,
         projected_execution_seconds=core_run_s, projected_reader_seconds=read_s*projected_raw/raw,
         zip64_roundtrip=dict(bytes=archive.stat().st_size, sha256=file_sha(archive), files=len(pilot_files))))
    save("retained-local-files.json", inventory(LOCAL))
    save("manifest.json", {p: item for p, item in inventory(QA).items() if p != "manifest.json"})


def figure_sheets():
    from PIL import Image, ImageDraw

    LOCAL.mkdir(parents=True, exist_ok=True)
    paths = sorted((PILOT / "figures").glob("*.png"))
    assert len(paths) == 20
    for start in range(0, len(paths), 5):
        sheet = Image.new("RGB", (1680, 1485), "white")
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(paths[start:start+5]):
            x, y = (index % 2) * 840, (index // 2) * 495
            with Image.open(path) as figure:
                figure.thumbnail((820, 460))
                sheet.paste(figure, (x, y+20))
            draw.text((x+15, y+5), path.name, fill="black")
        sheet.save(LOCAL / f"visual-review-{start//5+1}.png")


if __name__ == "__main__":
    QA.mkdir(parents=True, exist_ok=True)
    if "--preflight" in sys.argv:
        prior_and_plan()
    elif "--figures" in sys.argv:
        figure_sheets()
    else:
        final()
