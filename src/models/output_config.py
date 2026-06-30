"""
OutputConfig: parses and validates the SHAPE of a runtime projection config
(see assignment's example config image). This file does NOT do any projecting
-- it just turns raw config JSON into a typed, validated object that
services/projector.py can safely consume. Keeping parsing separate from
projection means projector.py doesn't need to defend against malformed config
dicts; by the time it gets an OutputConfig, the shape is already guaranteed.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

VALID_ON_MISSING = {"null", "omit", "error"}
VALID_TYPES = {"string", "number", "boolean", "string[]", "object", "object[]"}


class InvalidConfigError(Exception):
    pass


@dataclass(frozen=True)
class FieldSpec:
    path: str                       # output key, e.g. "primary_email"
    from_path: Optional[str]        # source path into CanonicalProfile.to_dict(), e.g. "emails[0]"
    type: str                       # "string" | "number" | "boolean" | "string[]" | "object" | "object[]"
    required: bool = False
    normalize: Optional[str] = None  # e.g. "E164", "canonical", "ISO-8601"

    @property
    def source_path(self) -> str:
        """The path to read from the canonical record; defaults to `path`
        itself if no remapping ('from') was given."""
        return self.from_path if self.from_path else self.path


@dataclass(frozen=True)
class OutputConfig:
    fields: List[FieldSpec]
    include_confidence: bool = True
    include_provenance: bool = True
    on_missing: str = "null"

    @staticmethod
    def from_dict(raw: Dict[str, Any]) -> "OutputConfig":
        if "fields" not in raw or not isinstance(raw["fields"], list) or not raw["fields"]:
            raise InvalidConfigError("config must contain a non-empty 'fields' list")

        on_missing = raw.get("on_missing", "null")
        if on_missing not in VALID_ON_MISSING:
            raise InvalidConfigError(
                f"on_missing must be one of {VALID_ON_MISSING}, got '{on_missing}'"
            )

        specs = []
        for i, f in enumerate(raw["fields"]):
            if "path" not in f:
                raise InvalidConfigError(f"fields[{i}] missing required 'path'")
            ftype = f.get("type", "string")
            if ftype not in VALID_TYPES:
                raise InvalidConfigError(
                    f"fields[{i}] ('{f['path']}') has invalid type '{ftype}', must be one of {VALID_TYPES}"
                )
            specs.append(FieldSpec(
                path=f["path"],
                from_path=f.get("from"),
                type=ftype,
                required=bool(f.get("required", False)),
                normalize=f.get("normalize"),
            ))

        return OutputConfig(
            fields=specs,
            include_confidence=bool(raw.get("include_confidence", True)),
            include_provenance=bool(raw.get("include_provenance", True)),
            on_missing=on_missing,
        )

    @staticmethod
    def default() -> "OutputConfig":
        """The assignment's default schema, expressed as an OutputConfig so the
        SAME projector code path handles default output and custom configs."""
        default_fields = [
            FieldSpec("candidate_id", None, "string", required=True),
            FieldSpec("full_name", None, "string"),
            FieldSpec("emails", None, "string[]"),
            FieldSpec("phones", None, "string[]", normalize="E164"),
            FieldSpec("location", None, "object"),
            FieldSpec("links", None, "object"),
            FieldSpec("headline", None, "string"),
            FieldSpec("years_experience", None, "number"),
            FieldSpec("skills", None, "object[]", normalize="canonical"),
            FieldSpec("experience", None, "object[]"),
            FieldSpec("education", None, "object[]"),
        ]
        return OutputConfig(
            fields=default_fields,
            include_confidence=True,
            include_provenance=True,
            on_missing="null",
        )
