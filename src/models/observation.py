"""
Observation: the single atomic fact unit that flows through the entire pipeline.

Every reader, regardless of source type, only ever emits a list of Observations.
Nothing downstream (normalizer, resolver, projector) knows anything about CSVs,
JSON blobs, or GitHub's API shape -- it only ever sees this one shape. This is
what keeps the system low-coupling: add a new source by writing a new reader
that emits Observations, and nothing else changes.
"""
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class Observation:
    # Canonical field name this observation is evidence for, e.g. "full_name",
    # "emails", "skills", "experience.company". Dotted/indexed paths are used
    # for nested/repeated fields so the resolver can group consistently.
    field: str

    # The value as extracted, BEFORE normalization.
    raw_value: Any

    # Which source this came from: "csv", "ats", "github", "resume".
    source: str

    # Stable identifier for the candidate within this source's data, used to
    # support match-key resolution (e.g. row id, ats candidate_id, github login).
    source_record_id: Optional[str] = None

    # How the value was extracted, for provenance/debugging, e.g.
    # "csv_column:current_company", "github_api:bio", "regex:phone_pattern".
    method: str = "direct"

    # Filled in by the Normalizer stage. Left None until normalization runs.
    normalized_value: Any = field(default=None)

    def with_normalized(self, value: Any) -> "Observation":
        """Return a new Observation with normalized_value set (frozen dataclass)."""
        return Observation(
            field=self.field,
            raw_value=self.raw_value,
            source=self.source,
            source_record_id=self.source_record_id,
            method=self.method,
            normalized_value=value,
        )

    @property
    def value(self) -> Any:
        """The value resolvers/analyzers should actually use: normalized if
        available, else raw. Keeps callers from having to check both."""
        return self.normalized_value if self.normalized_value is not None else self.raw_value
