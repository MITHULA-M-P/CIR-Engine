"""
ConfidencePolicy: the actual scoring formula (design doc §4). Kept separate
from models/confidence.py (data shape) and services/confidence_service.py
(orchestration across all fields).

Formula:
  - majority_agreement (>=2 sources agree)        -> 0.9
  - single_source_only                              -> 0.5
  - source_priority_tiebreak (real disagreement)    -> 0.3
  - no_value_found                                  -> 0.0
"""

SCORE_BY_METHOD = {
    "majority_agreement": 0.9,
    "single_source_only": 0.5,
    "source_priority_tiebreak": 0.3,
    "no_value_found": 0.0,
}

REASON_BY_METHOD = {
    "majority_agreement": "2 or more sources agree",
    "single_source_only": "only one source provided a value",
    "source_priority_tiebreak": "sources disagreed, resolved via priority order",
    "no_value_found": "no source provided a value",
}


def score_for(method: str) -> float:
    return SCORE_BY_METHOD.get(method, 0.0)


def reason_for(method: str) -> str:
    return REASON_BY_METHOD.get(method, "unknown resolution method")
