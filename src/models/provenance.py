"""
Provenance: records, for a single resolved field on the canonical profile,
which source(s) supplied the winning value and by what method it was decided.

This is what makes the system "explainable" per the assignment's constraints --
every field in the output is traceable back to a source and a method, not just
a value that appeared from nowhere.
"""
from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Provenance:
    field: str                      # canonical field name, e.g. "phones[0]"
    sources: List[str]              # all sources that had a value for this field
    winning_source: str             # source whose value was selected
    method: str                     # e.g. "majority_agreement", "source_priority",
                                     # "single_source_only", "no_value_found"

    def to_dict(self) -> dict:
        return {
            "field": self.field,
            "source": self.winning_source,
            "all_sources": self.sources,
            "method": self.method,
        }
