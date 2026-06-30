"""
ConfidenceService: thin orchestrator that aggregates per-field Confidence
scores into a profile-level overall_confidence. Kept separate from
policies/confidence_policy.py (the scoring formula for one field) so the
aggregation strategy (currently: mean of populated fields) can change
independently of how a single field's score is computed.
"""
from typing import List
from src.models.confidence import Confidence


def aggregate_overall_confidence(confidences: List[Confidence]) -> float:
    populated = [c.score for c in confidences if c.score > 0]
    if not populated:
        return 0.0
    return sum(populated) / len(populated)
