"""Validate the existing frozen schemas; do not maintain a second schema copy."""
from functools import lru_cache
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[2]/"docs/schemas/contract.schema.json"


@lru_cache(maxsize=None)
def _validator(definition: str):
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    if definition not in schema["$defs"]:
        raise ValueError("unknown frozen schema definition")
    return Draft202012Validator({"$schema": schema["$schema"], "$defs": schema["$defs"],
                                 "$ref": f"#/$defs/{definition}"})


def validate_config(config: dict) -> None:
    _validator("configuration").validate(config)
    if type(config["seed"]) is not int:
        raise ValueError("seed must be an integer")


def validate_descriptor(descriptor: dict) -> None:
    _validator("scenario_descriptor").validate(descriptor)


def validate_record(definition: str, record: dict) -> None:
    _validator(definition).validate(record)
