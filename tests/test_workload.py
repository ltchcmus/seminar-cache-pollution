from collections import Counter
import copy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import random

import pytest
from jsonschema import ValidationError

from cachepol.contracts import validate_descriptor
from cachepol import workload as w
from cachepol.storage import canonical_json
from cachepol.trace import ParsedTrace, Read, Source

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/"measure/scenarios.json").read_text(encoding="utf-8"))
LENGTHS = dict(warmup=20, pre=20, scan=20, post=60)


def base_rows(count=120):
    return [dict(seq=i, ts_s=str(i), key=f"real:cluster052:{['a', 'ế🙂', 'long'*10][i % 3]}", size_bytes=100+i)
            for i in range(count)]


@pytest.mark.parametrize("fraction,number", [(0, 0), (.1, 2), (.25, 5), (.5, 10)])
def test_independent_replacement_properties(fraction, number):
    base = base_rows()
    before, global_state = copy.deepcopy(base), random.getstate()
    permutation = w.scan_permutation(20, 20261127)
    positions = w.selected_positions(permutation, fraction)
    rows = list(w.generate_rows(base, "cluster052", "sim", LENGTHS, positions, 20261127))
    assert random.getstate() == global_state and base == before
    assert len(rows) == 120 and Counter(r["phase"] for r in rows) == LENGTHS
    assert sum(r["is_scan"] for r in rows) == number
    injected = [r["key"] for r in rows if r["is_scan"]]
    assert len(injected) == len(set(injected)) == number
    assert not set(injected).intersection(r["key"] for r in base)
    frequencies = Counter(r["key"] for r in rows)
    assert all(frequencies[key] == 1 for key in injected)
    for i, row in enumerate(rows):
        if row["is_scan"]:
            assert 40 <= i < 60
            assert row["key"] == f"scan:cluster052-sim:20261127:{i-40}"
            assert row["source_seq"] == ""
        else:
            assert row["key"] == base[i]["key"] and row["source_seq"] == i
        assert row["seq"] == i and row["size_bytes"] == 1024


def test_nested_positions_golden_fingerprints_and_dict_order_independence():
    permutation = w.scan_permutation(10000, 20261127)
    expected = json.loads((ROOT/"docs/s01/verification.json").read_text(encoding="utf-8"))["rng_recipe_fingerprints_not_workload_evidence"]["sim"]
    assert w.fingerprint(permutation) == expected["permutation_sha256"]
    previous = set()
    for fraction in (0, .1, .25, .5):
        positions = w.selected_positions(permutation, fraction)
        assert previous <= set(positions)
        assert w.fingerprint(positions) == expected["positions"][str(fraction)]
        previous = set(positions)
    reverse = dict(reversed(list(LENGTHS.items())))
    positions = w.selected_positions(w.scan_permutation(20, 20261127), .25)
    assert list(w.generate_rows(base_rows(), "cluster052", "sim", reverse, positions, 20261127)) == list(
        w.generate_rows(base_rows(), "cluster052", "sim", LENGTHS, positions, 20261127))


@pytest.mark.parametrize("capacity", [.01, .05, .1])
@pytest.mark.parametrize("ghost", [.1, .25])
def test_independent_budget_boundaries_and_generated_key_exclusion(capacity, ghost):
    base = base_rows()
    fields = w.budget_fields(base, capacity, ghost)
    costs = {r["key"]: 1088+len(r["key"].encode("utf-8")) for r in base}
    expected_w = sum(costs.values())
    expected_nominal = int(Decimal(str(capacity))*expected_w)
    required = 16*max(costs.values())
    minimum = required
    while minimum-int(Decimal(str(ghost))*minimum) < required:
        minimum += 1
    assert fields["base_working_set_bytes"] == expected_w
    assert fields["nominal_budget_bytes"] == expected_nominal
    assert fields["minimum_budget_bytes"] == minimum
    assert fields["budget_bytes"] == max(expected_nominal, minimum)
    assert fields["resident_budget_twohit_bytes"] >= required
    assert fields["minimum_budget_adjusted"] is True
    for fraction in (0, .1, .25, .5):
        positions = w.selected_positions(w.scan_permutation(20, 20261127), fraction)
        rows = list(w.generate_rows(base, "cluster052", "sim", LENGTHS, positions, 20261127))
        assert all(r["size_bytes"] == 1024 for r in rows)
        assert w.budget_fields(base, capacity, ghost) == fields


def test_nominal_budget_without_minimum_adjustment():
    rows = [dict(seq=i, key=f"real:cluster052:key{i}") for i in range(10000)]
    budget = w.budget_fields(rows, .1)
    assert not budget["minimum_budget_adjusted"]
    assert budget["budget_bytes"] == budget["nominal_budget_bytes"]
    with pytest.raises(ValueError):
        w.budget_fields([], .1)


@pytest.mark.parametrize("bad", [True, -1, 2, float("nan"), "0.1"])
def test_invalid_fractions(bad):
    with pytest.raises(ValueError):
        w.selected_positions(list(range(20)), bad)


def test_invalid_generator_shapes_and_collision_namespace():
    for positions in ([0, 0], [-1], [20], [True]):
        with pytest.raises(ValueError):
            list(w.generate_rows(base_rows(), "cluster052", "sim", LENGTHS, positions, 20261127))
    invalid = base_rows()
    invalid[0]["key"] = "scan:cluster052-sim:20261127:0"
    with pytest.raises(ValueError):
        list(w.generate_rows(invalid, "cluster052", "sim", LENGTHS, [], 20261127))
    with pytest.raises(ValueError):
        list(w.generate_rows(base_rows(100), "cluster052", "sim", LENGTHS, [], 20261127))
    with pytest.raises(ValueError):
        w.selected_positions([0, 0], .25)
    with pytest.raises(ValueError):
        w.phase_boundaries(dict(warmup=0, pre=1, scan=1, post=1))


def test_payload_is_deterministic_key_derived_and_exact_size():
    expected = hashlib.sha256("ế🙂".encode("utf-8")).digest()*32
    assert w.payload_for_key("ế🙂") == expected
    assert len(w.payload_for_key("ế🙂", 17)) == 17
    assert w.payload_for_key("ế🙂") != w.payload_for_key("other")
    with pytest.raises(ValueError):
        w.payload_for_key("a", True)


def test_canonical_csv_encoding_newlines_and_overwrite(tmp_path):
    rows = list(w.generate_rows(base_rows(), "cluster052", "sim", LENGTHS, [], 20261127))
    first, second = tmp_path/"one.csv", tmp_path/"nested/two.csv"
    assert w._write_workload(first, iter(rows)) == w._write_workload(second, iter(rows))
    assert first.read_bytes() == second.read_bytes()
    assert first.read_bytes().startswith(b"seq,phase,key,size_bytes,is_scan,source_seq\n")
    assert b"\r" not in first.read_bytes() and not first.read_bytes().startswith(b"\xef\xbb\xbf")
    assert "ế🙂".encode("utf-8") in first.read_bytes()
    changed = copy.deepcopy(rows)
    changed[-1]["key"] = "different"
    with pytest.raises(FileExistsError):
        w._write_workload(first, iter(changed))


@pytest.fixture
def prepared_toy_sources(monkeypatch, tmp_path):
    sources = {}
    for trace in ("cluster052", "cluster017"):
        reads = [Read(str(i//100), f"real:{trace}:k{i % 30}", 100, "get", i) for i in range(60000)]
        sources[trace] = ParsedTrace(Source(trace, "https://example.invalid/"+trace, "0"*64), reads,
                                     {r.key: 100 for r in reads[:30]}, set(), dict(fixture_only=True))
    monkeypatch.setattr(w, "verify_source_documents", lambda *a, **k: {})
    monkeypatch.setattr(w, "acquire_prefix", lambda *a, **k: Path("unused-unit-source"))
    monkeypatch.setattr(w, "parse_prefix", lambda path, source: sources[source.trace_id])
    for source in (*w.SOURCES.values(), *w.SOURCE_DOCUMENTS):
        file = tmp_path/f"raw/{source.trace_id}.acquisition.json"
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(canonical_json({"fixture_only": True, "trace_id": source.trace_id,
                                        "source_url": source.url, "source_commit": w.SOURCE_COMMIT,
                                        "raw_bytes": source.prefix_bytes, "raw_sha256": source.sha256,
                                        "acquisition_date": "2000-01-01T00:00:00Z", "method": "unit-fixture"}))
    return tmp_path


def test_prepare_matrix_schema_controls_dedup_idempotence_and_no_global_rng(prepared_toy_sources):
    root, state = prepared_toy_sources, random.getstate()
    descriptors = w.prepare(copy.deepcopy(CONFIG), root, offline=True)
    assert random.getstate() == state
    assert len(descriptors) == 26
    assert Counter(d["layer"] for d in descriptors) == {"sim": 24, "db": 2}
    assert len({d["workload_path"] for d in descriptors}) == 10
    metadata = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    indexed = {d["scenario_id"]: d for d in descriptors}
    for descriptor in descriptors:
        validate_descriptor(descriptor)
        assert hashlib.sha256((root/descriptor["workload_path"]).read_bytes()).hexdigest() == descriptor["workload_sha256"]
        control = indexed[metadata["scenario_metadata"][descriptor["scenario_id"]]["matched_control_id"]]
        assert control["scan_fraction"] == 0 and control["budget_bytes"] == descriptor["budget_bytes"]
        for key in ("trace_id", "layer", "seed", "phase_lengths", "policies", "config_sha256"):
            assert control[key] == descriptor[key]
    before = {p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
    assert w.prepare(CONFIG, root, offline=True) == descriptors
    after = {p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
    assert before == after
    scenario_file = root/"scenarios.json"
    scenario_file.write_bytes(b"corrupted")
    with pytest.raises(FileExistsError):
        w.prepare(CONFIG, root, offline=True)
    assert scenario_file.read_bytes() == b"corrupted"


def test_historical_acquisition_accepts_fresh_clone_receipt_dates(prepared_toy_sources):
    root = prepared_toy_sources
    first = w.prepare(CONFIG, root, offline=True)
    archived = (root/"acquisition.json").read_bytes()
    receipt = root/"raw/cluster052.acquisition.json"
    current = json.loads(receipt.read_text(encoding="utf-8"))
    current.update(acquisition_date="2001-01-01T00:00:00Z", method="fresh-unit-cache")
    receipt.write_bytes(canonical_json(current))
    assert w.prepare(CONFIG, root, offline=True) == first
    assert (root/"acquisition.json").read_bytes() == archived
    current["raw_sha256"] = "wrong"
    receipt.write_bytes(canonical_json(current))
    with pytest.raises(w.DataError):
        w.prepare(CONFIG, root, offline=True)


@pytest.mark.parametrize("mutation", [lambda c: c.update(seed=1), lambda c: c["db"].update(concurrency=2),
                                     lambda c: c["sim"]["phase_lengths"].update(scan=1),
                                     lambda c: c.update(ghost_fraction=.2)])
def test_invalid_frozen_configuration_rejected_before_io(tmp_path, mutation):
    config = copy.deepcopy(CONFIG)
    mutation(config)
    with pytest.raises(ValidationError):
        w.prepare(config, tmp_path/"not-created", offline=True)
    assert not (tmp_path/"not-created").exists()


@pytest.mark.parametrize("field,value", [("python_version", "3.12.6"), ("python_implementation", "PyPy")])
def test_nonfrozen_runtime_rejected_before_io(tmp_path, monkeypatch, field, value):
    monkeypatch.setattr(w.platform, field, lambda: value)
    with pytest.raises(RuntimeError, match="CPython 3.12.5"):
        w.prepare(CONFIG, tmp_path/"not-created", offline=True)
    assert not (tmp_path/"not-created").exists()
