"""
VerificationSummary: the optional "Trust Report" bonus output (CDIRE concept
from the original pitch), demoted to a single, scoped analyzer per the
assignment's actual requirements. Reads the SAME CandidateEvidenceStore the
Resolver used -- no re-derivation, no duplicate grouping logic. This is what
the EvidenceStore refactor buys: both the decision-maker (Resolver) and the
explainer (VerificationSummary) read from one shared, already-organized view
of the evidence.

This is intentionally separate from the required canonical_profile output --
it's an additive explainability artifact, not a schema replacement.
"""
from typing import Dict, Any
from src.models.evidence_store import CandidateEvidenceStore
from src.models.canonical_profile import CanonicalProfile


def summarize(profile: CanonicalProfile, store: CandidateEvidenceStore) -> Dict[str, Any]:
    verified_skills = []
    single_source_skills = []
    for name in sorted(store.skills.keys()):
        srcs = store.sources_for_skill(name)
        (verified_skills if len(srcs) >= 2 else single_source_skills).append({"name": name, "sources": srcs})

    verified_projects = []
    single_source_projects = []
    for name in sorted(store.projects.keys()):
        srcs = store.sources_for_project(name)
        (verified_projects if len(srcs) >= 2 else single_source_projects).append({"name": name, "sources": srcs})

    github_only_skills = [s["name"] for s in single_source_skills if s["sources"] == ["github"]]

    total_skills = len(store.skills)
    verification_rate = round(len(verified_skills) / total_skills, 2) if total_skills else None

    conflicts = [p.to_dict() for p in profile.provenance if p.method == "source_priority_tiebreak"]

    return {
        "candidate_id": profile.candidate_id,
        "verified_skills": verified_skills,
        "single_source_skills": single_source_skills,
        "additional_skills_from_github_only": github_only_skills,
        "verified_projects": verified_projects,
        "single_source_projects": single_source_projects,
        "skill_verification_rate": verification_rate,
        "unresolved_conflicts": conflicts,
        "overall_confidence": round(profile.overall_confidence, 2),
    }
