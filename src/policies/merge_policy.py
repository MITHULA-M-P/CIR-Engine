"""
MergePolicy: given all (normalized) Observations for one candidate's one
field, decide the winning value and the method used to pick it. This is pure
decision logic -- no I/O, no mutation -- so it's easy to unit test in
isolation (see tests/test_merge_policy.py).

Decision rule (matches design doc §4):
  1. If >=2 sources agree on the same normalized value -> that value wins,
     method = "majority_agreement".
  2. Else if only one source has a value -> that value wins,
     method = "single_source_only".
  3. Else (genuine disagreement, no majority) -> use source priority order,
     method = "source_priority_tiebreak".
  4. No observations at all -> (None, "no_value_found").
"""
from collections import Counter
from typing import List, Tuple, Optional
from src.models.observation import Observation
from src.policies.source_priority import rank


def resolve_field(field: str, observations: List[Observation]) -> Tuple[Optional[any], str, List[str], str]:
    """Returns (winning_value, method, all_sources_involved, winning_source)."""
    if not observations:
        return None, "no_value_found", [], "none"

    sources_involved = sorted({o.source for o in observations})

    # Group by normalized value (hashable values only; dict/list values are
    # compared by their JSON-ish repr to allow grouping without crashing).
    def key_of(v):
        try:
            return v if isinstance(v, (str, int, float, bool, type(None))) else repr(v)
        except Exception:
            return repr(v)

    counts = Counter(key_of(o.value) for o in observations)
    top_value_key, top_count = counts.most_common(1)[0]

    if top_count >= 2:
        for o in observations:
            if key_of(o.value) == top_value_key:
                return o.value, "majority_agreement", sources_involved, o.source

    if len(sources_involved) == 1:
        return observations[0].value, "single_source_only", sources_involved, observations[0].source

    # Genuine disagreement -- break tie via source priority order.
    best = min(observations, key=lambda o: rank(o.source, field))
    return best.value, "source_priority_tiebreak", sources_involved, best.source
