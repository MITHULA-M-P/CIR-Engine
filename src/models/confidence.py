"""
Confidence: data shape only. This file does NOT decide how confidence is
computed -- that logic lives in policies/confidence_policy.py. Keeping the
shape and the scoring math in separate files means you can change the scoring
formula without touching anything that consumes a Confidence value.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Confidence:
    field: str
    score: float          # 0.0 - 1.0
    reason: str            # short human-readable explanation, e.g.
                            # "2 sources agree" / "single source only" / "conflict, used priority order"

    def to_dict(self) -> dict:
        return {"field": self.field, "score": round(self.score, 2), "reason": self.reason}
