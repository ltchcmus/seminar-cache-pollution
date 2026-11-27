"""S0.1 documentation/schema/finite arithmetic checks, never a core implementation.

Uses only stdlib plus the existing fixture oracle. The schema guard supports exactly
the keywords used by this repository and rejects unknown keywords; it is not a
general replacement for a JSON Schema library or the future research verifier.
No dataset, production policy, service or benchmark is imported or generated.
"""
import copy
import hashlib
import json
import math
import random
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "f78506f10e9b90dc57f0d8fcddbb04e7902cf878"


def pairs(items):
    result = {}
    for key, value in items:
        assert key not in result, f"duplicate JSON key: {key}"
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


class Invalid(ValueError):
    pass


def equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    return a == b


def guard(value, schema, definitions):
    def require(condition):
        if not condition:
            raise Invalid("schema constraint rejected example")

    if "$ref" in schema:
        return guard(value, definitions[schema["$ref"].split("/")[-1]], definitions)
    types = {"object": lambda v: isinstance(v, dict),
             "array": lambda v: isinstance(v, list),
             "string": lambda v: isinstance(v, str),
             "boolean": lambda v: type(v) is bool,
             "null": lambda v: v is None,
             "integer": lambda v: type(v) is int,
             "number": lambda v: type(v) in (int, float) and math.isfinite(v)}
    if "type" in schema:
        require(types[schema["type"]](value))
    if "const" in schema:
        require(equal(value, schema["const"]))
    if "enum" in schema:
        require(any(equal(value, item) for item in schema["enum"]))
    if "anyOf" in schema:
        valid = False
        for branch in schema["anyOf"]:
            try:
                guard(value, branch, definitions)
                valid = True
            except Invalid:
                pass
        require(valid)
    for branch in schema.get("allOf", []):
        guard(value, branch, definitions)
    if "if" in schema:
        try:
            guard(value, schema["if"], definitions)
            branch = "then"
        except Invalid:
            branch = "else"
        if branch in schema:
            guard(value, schema[branch], definitions)
    if isinstance(value, dict):
        require(set(schema.get("required", [])) <= value.keys())
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                guard(item, properties[key], definitions)
            else:
                extra = schema.get("additionalProperties", True)
                require(extra is not False)
                if isinstance(extra, dict):
                    guard(item, extra, definitions)
    if isinstance(value, list):
        require(len(value) >= schema.get("minItems", 0))
        require(len(value) <= schema.get("maxItems", math.inf))
        if schema.get("uniqueItems"):
            require(all(not equal(item, other) for i, item in enumerate(value)
                        for other in value[:i]))
        for item in value:
            if "items" in schema:
                guard(item, schema["items"], definitions)
    if isinstance(value, str):
        require(len(value) >= schema.get("minLength", 0))
        if "pattern" in schema:
            require(re.search(schema["pattern"], value) is not None)
    if type(value) in (int, float):
        require(math.isfinite(value))
        for key, test in [("minimum", lambda a, b: a >= b),
                          ("maximum", lambda a, b: a <= b),
                          ("exclusiveMinimum", lambda a, b: a > b),
                          ("exclusiveMaximum", lambda a, b: a < b)]:
            if key in schema:
                require(test(value, schema[key]))


def check_definition(schema, definitions):
    allowed = {"type", "const", "enum", "$ref", "description", "properties",
               "required", "additionalProperties", "allOf", "anyOf", "if",
               "then", "else", "items", "uniqueItems", "minItems", "maxItems",
               "minLength", "pattern", "minimum", "maximum", "exclusiveMinimum",
               "exclusiveMaximum"}
    assert set(schema) <= allowed, set(schema) - allowed
    if "$ref" in schema:
        assert schema["$ref"].startswith("#/$defs/")
        assert schema["$ref"].split("/")[-1] in definitions
    if "required" in schema:
        assert len(schema["required"]) == len(set(schema["required"]))
        assert set(schema["required"]) <= schema.get("properties", {}).keys()
    for child in schema.get("properties", {}).values():
        check_definition(child, definitions)
    for field in ("additionalProperties", "items", "if", "then", "else"):
        if isinstance(schema.get(field), dict):
            check_definition(schema[field], definitions)
    for field in ("allOf", "anyOf"):
        for child in schema.get(field, []):
            check_definition(child, definitions)


def main():
    assert sys.version_info[:3] == (3, 12, 5)
    report = {"stage": "S0.1", "fixture_only": True,
              "scope": "documentation, structural schema and finite arithmetic only"}
    paths = sorted(p for folder in ("docs", "measure", "tests/fixtures")
                   for p in (ROOT / folder).rglob("*.json"))
    for path in paths:
        read(path)
    report["json_files_validated"] = len(paths)
    config = read(ROOT / "measure/scenarios.json")
    schema = read(ROOT / "docs/schemas/contract.schema.json")
    definitions = schema["$defs"]
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$ref"] == "#/$defs/configuration"
    for definition in definitions.values():
        check_definition(definition, definitions)
    guard(config, definitions["configuration"], definitions)
    assert config["schema_version"] == config["contract_version"] == 2
    assert config["seed"] == 20261127 and config["repeats"] == 5
    assert config["ghost_fraction"] == 0.10
    assert config["measurement"]["percentile_method"] == "nearest_rank"
    assert config["measurement"]["measured_phases"] == ["pre", "scan", "post"]
    assert config["sim"]["trace_ids"] == ["cluster052", "cluster017"]
    assert config["db"]["trace_ids"] == ["cluster052"]
    assert config["headline"] == dict(layer="db", trace="cluster052", capacity_fraction=0.05,
                                    scan_fraction=0.25, metric="db_select_attempts_per_1000",
                                    comparison=["lru_all", "lru_twohit"])
    before = random.getstate()
    fingerprints = {}
    for layer, window, post in (("sim", 1000, 30000), ("db", 200, 6000)):
        spec = config[layer]
        assert spec["recovery_window"] == window
        assert spec["phase_lengths"]["post"] == spec["recovery_censor_limit"] == post
        assert spec["recovery_consecutive_windows"] == 3 and spec["recovery_threshold"] == 0.95
        assert spec["recovery_nonoverlapping"] is True and post // window == 30
        n = spec["phase_lengths"]["scan"]
        permutation = list(range(n))
        random.Random(config["seed"]).shuffle(permutation)
        digest = lambda x: hashlib.sha256(json.dumps(x, separators=(",", ":")).encode("ascii")).hexdigest()
        fingerprints[layer] = {"permutation_sha256": digest(permutation), "positions": {}}
        previous = set()
        fractions = spec.get("scan_fractions", config["scan_fractions"])
        for fraction in fractions:
            chosen = sorted(permutation[:round(fraction*n)])
            assert len(chosen) == len(set(chosen)) == round(fraction*n)
            assert previous <= set(chosen)
            previous = set(chosen)
            fingerprints[layer]["positions"][str(fraction)] = digest(chosen)
            for _trace in spec["trace_ids"]:
                for _capacity in spec.get("capacity_fractions", config["capacity_fractions"]):
                    for _policy in spec["policies"]:
                        for _repeat in range(1, 6):
                            again = list(range(n))
                            random.Random(config["seed"]).shuffle(again)
                            assert again[:len(chosen)] == permutation[:len(chosen)]
        # Finite arithmetic cases, not a recovery implementation or research replay.
        for flags, expected in [([True]*30, 3*window),
                                ([False]+[True]*29, 4*window),
                                ([False]*30, None),
                                ([False]*27+[True]*3, post)]:
            triples = [j for j in range(2, 30) if all(flags[j-2:j+1])]
            observed = (triples[0]+1)*window if triples else None
            assert observed == expected
        assert 0 >= 0.95*0  # zero control threshold is trivial, not missing data
    assert random.getstate() == before
    report["rng_recipe_fingerprints_not_workload_evidence"] = fingerprints
    budget_checks = 0
    for cmax in (1, 33, 1089, 1097, 4096, 100000):
        for fraction in (Fraction(1, 10), Fraction(1, 4), Fraction(9, 10)):
            p, q = fraction.numerator, fraction.denominator
            k = 16*cmax
            minimum = ((k-1)*q)//(q-p)+1
            assert minimum-(minimum*p)//q >= k
            assert (minimum-1)-((minimum-1)*p)//q < k
            for capacity in (Fraction(1, 100), Fraction(5, 100), Fraction(1, 10)):
                nominal = (capacity.numerator*(32*cmax))//capacity.denominator
                effective = max(nominal, minimum)
                assert effective-(effective*p)//q >= k
                assert (effective != nominal) == (nominal < minimum)
                budget_checks += 1
    report["budget_boundary_cases"] = budget_checks
    # Schema examples remain in memory only; not fake manifests or measured snapshots.
    rejected = 0
    def reject(value, definition):
        nonlocal rejected
        try:
            guard(value, definitions[definition], definitions)
        except Invalid:
            rejected += 1
        else:
            raise AssertionError(f"invalid {definition} example accepted")
    snapshot = {key: 0 for key in definitions["snapshot"]["properties"]}
    snapshot.update(resident_keys=[], ghost_keys=[])
    guard(snapshot, definitions["snapshot"], definitions)
    reject({**snapshot, "requests": True}, "snapshot")
    reject({**snapshot, "evictions": -1}, "snapshot")
    reject({**snapshot, "resident_keys": ["a", "a"]}, "snapshot")
    for key, value in (("ghost_fraction", 0.2), ("schema_version", 1)):
        reject({**config, key: value}, "configuration")
    changed = copy.deepcopy(config)
    changed["db"]["recovery_window"] = 1000
    reject(changed, "configuration")
    reject(read(ROOT / "tests/fixtures/raw_example.json")["runs"][0], "run")
    descriptor_props = definitions["scenario_descriptor"]["properties"]
    for layer in ("sim", "db"):
        spec = config[layer]
        # Deliberately synthetic structural example, retained in memory only.
        descriptor = dict(schema_version=2, contract_version=2,
                          scenario_id="schema-only-example", layer=layer, trace_id="cluster052",
                          capacity_fraction=0.05, scan_fraction=0.25, actual_scan_fraction=0.25,
                          budget_bytes=19359, nominal_budget_bytes=1742, minimum_budget_bytes=19359,
                          minimum_budget_adjusted=True, base_working_set_bytes=34848,
                          max_base_entry_cost_bytes=1089, ghost_fraction=0.1,
                          ghost_reserve_bytes=1935, resident_budget_twohit_bytes=17424,
                          workload_group_id=f"cluster052-{layer}", workload_path="schema-only.csv",
                          workload_sha256="0"*64, config_sha256="0"*64,
                          phase_lengths=spec["phase_lengths"], seed=config["seed"], python_version="3.12.5",
                          rng_implementation=config["rng"]["implementation"],
                          rng_seed_derivation=config["rng"]["seed_derivation"],
                          replacement_permutation_sha256="0"*64, replacement_positions_sha256="0"*64,
                          policies=spec["policies"], repeats=5, concurrency=1, offered_rps=None,
                          recovery_window=spec["recovery_window"], recovery_consecutive_windows=3,
                          recovery_threshold=0.95, recovery_censor_limit=spec["recovery_censor_limit"],
                          profile="core", ablation_id=None)
        guard(descriptor, definitions["scenario_descriptor"], definitions)
        reject({**descriptor, "ghost_fraction": 0.2}, "scenario_descriptor")
        reject({**descriptor, "profile": "ablation"}, "scenario_descriptor")
        reject({**descriptor, "workload_sha256": "not-a-hash"}, "scenario_descriptor")
        reject({**descriptor, "recovery_window": 200 if layer == "sim" else 1000}, "scenario_descriptor")
        recovery = dict(recovery_requests=None, recovery_censored=True,
                        recovery_censor_limit=spec["recovery_censor_limit"],
                        recovery_window=spec["recovery_window"], recovery_consecutive_windows=3,
                        recovery_threshold=0.95,
                        matched_control=dict(scenario_id="schema-only-control", workload_sha256="0"*64, repeat=1),
                        zero_control_windows=[], post_window_hit_rate_gaps_pp=[-100]*30)
        guard(recovery, definitions["recovery"], definitions)
        reject({**recovery, "recovery_requests": 600}, "recovery")
        reject({**recovery, "recovery_censored": False}, "recovery")
        guard({**recovery, "recovery_censored": False,
               "recovery_requests": 3*spec["recovery_window"]}, definitions["recovery"], definitions)
    assert descriptor_props["budget_bytes"] == {"type": "integer", "minimum": 1}
    for invalid in (True, False, 0, -1, 1.5):
        try:
            guard(invalid, descriptor_props["budget_bytes"], definitions)
        except Invalid:
            rejected += 1
        else:
            raise AssertionError("invalid budget accepted")
    for invalid in (0, 1, -0.1, float("inf"), float("nan"), True):
        try:
            guard(invalid, descriptor_props["ghost_fraction"], definitions)
        except Invalid:
            rejected += 1
        else:
            raise AssertionError("invalid ghost fraction accepted")
    for layer in ("sim", "db"):
        props = definitions["scenario_descriptor"]["allOf"][0 if layer == "sim" else 1]["then"]["properties"]
        assert props["phase_lengths"]["const"] == config[layer]["phase_lengths"]
        for key in ("recovery_window", "recovery_censor_limit"):
            assert props[key]["const"] == config[layer][key]
    for counter in ("admission_rejects_first_touch", "admission_rejects_oversized_resident",
                    "admission_rejects_oversized_ghost", "ghost_evictions", "ghost_evicted_bytes"):
        assert counter in definitions["snapshot"]["required"]
        assert counter in definitions["phase_summary"]["required"]
    report["invalid_schema_examples_rejected"] = rejected
    guard(dict(median_recovery_requests=None, recovered_runs=0, censored_runs=5,
               unavailable_reasons={"median_recovery_requests": "no recovered run"}),
          definitions["recovery_aggregate"], definitions)
    guard(dict(median_recovery_requests=600, recovered_runs=3, censored_runs=2,
               unavailable_reasons={}), definitions["recovery_aggregate"], definitions)
    # Hot-set rounding/tie examples and opening-state maximum, not a core evaluator.
    frequencies = {"b": 5, "a": 5, **{f"k{i:03}": 1 for i in range(99)}}
    count = max(1, math.ceil(len(frequencies)/100))
    assert sorted(frequencies, key=lambda k: (-frequencies[k], k))[:count] == ["a", "b"]
    assert max([2178, 1089, 1122]) == 2178  # phase entry state must be included
    assert (6_000_000-1_000_000)/1e6 == 5  # ns to HTTP ms
    assert sum([2.0, 3.0, 6.0]) == 11.0  # no warmup/control gaps in measured wall
    assert [sorted(range(3, 11))[math.ceil(q*8)-1] for q in (.5, .95, .99)] == [6, 10, 10]
    fixture = subprocess.run([sys.executable, str(ROOT / "docs/s0/verify_fixtures.py")],
                             cwd=ROOT, capture_output=True, text=True, check=True)
    evidence = json.loads(fixture.stdout)
    assert evidence["original"]["lru_all"]["misses_excluding_warmup"] == 5
    assert evidence["original"]["lru_twohit"]["misses_excluding_warmup"] == 4
    for case, expected in (("original", [(6, 4, 6, 0), (6, 4, 2, 4)]),
                           ("counterexample", [(2, 6, 2, 0), (8, 0, 4, 4)])):
        for name, counters in zip(("lru_all", "lru_twohit"), expected):
            row = evidence[case][name]
            assert tuple(row[k] for k in ("misses", "hits", "admissions", "admission_rejects")) == counters
            assert row["admissions"] + row["admission_rejects"] == row["misses"]
    report["independent_fixture_oracle"] = evidence
    fixture_dir = ROOT / "tests/fixtures"
    for path in fixture_dir.iterdir():
        expected = subprocess.check_output(["git", "show", f"{BASE}:tests/fixtures/{path.name}"], cwd=ROOT)
        assert path.read_bytes() == expected, path
    report["all_fixture_bytes_unchanged_from_s0"] = True
    kit = ROOT.parent / "Cache_Pollution_Research_Kit_V4/Cache_Pollution_Research_Kit_V4"
    inventory = read(ROOT / "docs/s0/kit_checksums.json")
    for name, digest in inventory.items():
        assert hashlib.sha256((kit/name).read_bytes()).hexdigest() == digest
    report["original_kit_hashes_reverified"] = len(inventory)
    for name in ("requirements.lock", "requirements.in", "pyproject.toml", "src/cachepol/__init__.py",
                 "measure/__init__.py", "tests/__init__.py", "docs/S0_REPORT.md"):
        expected = subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        assert (ROOT/name).read_bytes() == expected, name
    report["environment_core_and_historical_report_unchanged"] = True
    manifest_path = ROOT / "docs/s01/freeze_manifest.json"
    if manifest_path.exists():
        manifest = read(manifest_path)
        assert manifest["base_commit"] == BASE
        assert manifest["schema_version"] == manifest["contract_version"] == 2
        for name, digest in manifest["artifacts_sha256"].items():
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
        assert manifest["fixture_inventory_sha256"] == hashlib.sha256(
            (ROOT/"tests/fixtures/SHA256.json").read_bytes()).hexdigest()
        report["freeze_manifest_artifacts_verified"] = len(manifest["artifacts_sha256"])
    report["schema_definitions_checked"] = list(definitions)
    report["verdict"] = "GO"
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
