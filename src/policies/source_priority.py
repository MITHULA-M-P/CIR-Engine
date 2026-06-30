"""
SourcePriority: the fixed fallback order used when sources disagree on a
field and there's no majority. Different field categories get different
priority orders, per the design doc's reasoning:
  - identity fields (name/email/phone/company/title): structured sources are
    harder to typo/fabricate than free-text/API-derived ones -> CSV > ATS > GitHub
  - skill/project evidence: code-derived evidence is harder to fabricate than
    self-reported text -> GitHub > CSV > ATS (CSV/ATS rarely carry skills anyway)
"""
from typing import List

IDENTITY_PRIORITY: List[str] = ["csv", "ats", "github"]
EVIDENCE_PRIORITY: List[str] = ["github", "csv", "ats"]

IDENTITY_FIELDS = {"full_name", "email", "phone", "current_company", "title"}
EVIDENCE_FIELDS = {"skill", "project"}


def priority_order_for(field: str) -> List[str]:
    if field in EVIDENCE_FIELDS:
        return EVIDENCE_PRIORITY
    return IDENTITY_PRIORITY


def rank(source: str, field: str) -> int:
    """Lower is higher priority. Unknown sources sort last."""
    order = priority_order_for(field)
    return order.index(source) if source in order else len(order)
