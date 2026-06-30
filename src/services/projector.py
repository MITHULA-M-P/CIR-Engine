"""
Projector: the runtime-configurable output layer (assignment's "required
twist"). Takes ONE CanonicalProfile and ONE OutputConfig and produces a plain
dict matching exactly what the config asked for -- field subset, renames,
per-field re-normalization, provenance/confidence toggles, and missing-value
policy. This is the ONLY place that knows about OutputConfig; resolver.py and
CanonicalProfile never need to change when a new config shape is requested.
"""
import logging
from typing import Any, Dict, Optional
from src.models.canonical_profile import CanonicalProfile
from src.models.output_config import OutputConfig, FieldSpec
from src.utils.phone_utils import normalize_phone
from src.utils.skill_mapper import canonicalize_skill

logger = logging.getLogger(__name__)


class ProjectionError(Exception):
    pass


def _get_path(record: Dict[str, Any], path: str) -> Any:
    """Resolve a dotted/indexed path like 'emails[0]' or 'skills[].name'
    against the canonical record dict. Returns None if the path doesn't
    resolve -- never raises, since missing data is expected and handled by
    on_missing policy, not by exceptions."""
    if path is None:
        return None

    # Handle list-flatten syntax: "skills[].name" -> list of record['skills'][i]['name']
    if "[]." in path:
        list_field, sub_field = path.split("[].", 1)
        items = record.get(list_field, [])
        if not isinstance(items, list):
            return None
        return [item.get(sub_field) for item in items if isinstance(item, dict) and sub_field in item]

    # Handle single index syntax: "emails[0]"
    if "[" in path and path.endswith("]"):
        field_name, idx_part = path[:-1].split("[")
        try:
            idx = int(idx_part)
        except ValueError:
            return None
        items = record.get(field_name)
        if not isinstance(items, list) or idx >= len(items):
            return None
        return items[idx]

    # Dotted nested path: "location.city"
    if "." in path:
        cur: Any = record
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur

    return record.get(path)


def _apply_normalize(value: Any, normalize: Optional[str]) -> Any:
    if normalize is None or value is None:
        return value
    if normalize == "E164":
        return normalize_phone(value) if isinstance(value, str) else value
    if normalize == "canonical":
        if isinstance(value, list):
            return [canonicalize_skill(v) if isinstance(v, str) else v for v in value]
        return canonicalize_skill(value) if isinstance(value, str) else value
    # Unknown normalize directive: leave value as-is rather than failing the
    # whole projection over a config typo.
    logger.warning(f"Projector: unknown normalize directive '{normalize}', leaving value unchanged")
    return value


def _apply_missing_policy(spec: FieldSpec, on_missing: str, output: Dict[str, Any]):
    if on_missing == "error":
        raise ProjectionError(f"required field '{spec.path}' is missing and on_missing=error")
    if on_missing == "omit":
        return  # simply don't add the key
    output[spec.path] = None  # "null" policy


def project(profile: CanonicalProfile, config: OutputConfig) -> Dict[str, Any]:
    record = profile.to_dict()
    output: Dict[str, Any] = {}

    for spec in config.fields:
        value = _get_path(record, spec.source_path)
        value = _apply_normalize(value, spec.normalize)

        is_missing = value is None or value == [] or value == {}
        if is_missing:
            if spec.required and config.on_missing == "error":
                raise ProjectionError(f"required field '{spec.path}' is missing")
            _apply_missing_policy(spec, config.on_missing, output)
            continue

        output[spec.path] = value

    if config.include_provenance:
        output["provenance"] = record.get("provenance", [])
    if config.include_confidence:
        output["overall_confidence"] = record.get("overall_confidence", 0.0)

    return output
