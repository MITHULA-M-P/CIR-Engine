"""
Validator: checks a PROJECTED output dict against the OutputConfig that
produced it -- required fields present, basic type-shape sanity. This runs
AFTER projection and BEFORE the result is returned/written, per the
assignment's "validate output before returning it" constraint.

Deliberately lightweight (no external jsonschema dependency) -- a hand-rolled
checker is enough to validate against a config-derived shape and keeps the
project dependency-free.
"""
from typing import Any, Dict, List
from src.models.output_config import OutputConfig

TYPE_CHECKS = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "string[]": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "object": lambda v: isinstance(v, dict),
    "object[]": lambda v: isinstance(v, list) and all(isinstance(x, dict) for x in v),
}


class ValidationError(Exception):
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__(f"{len(errors)} validation error(s): " + "; ".join(errors))


def validate(output: Dict[str, Any], config: OutputConfig) -> None:
    errors: List[str] = []

    for spec in config.fields:
        present = spec.path in output
        value = output.get(spec.path)

        if spec.required and (not present or value is None):
            errors.append(f"required field '{spec.path}' is missing or null")
            continue

        if not present or value is None:
            continue  # optional + missing is fine

        check = TYPE_CHECKS.get(spec.type)
        if check and not check(value):
            errors.append(f"field '{spec.path}' expected type '{spec.type}', got {type(value).__name__}")

    if errors:
        raise ValidationError(errors)
