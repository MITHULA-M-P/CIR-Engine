"""
Resolver: consumes CandidateEvidenceStore objects (already grouped by
services/evidence_builder.py) and decides, per field, which value wins --
using merge_policy for the decision and confidence_policy for the score.
This file does NOT do any candidate-matching/grouping anymore -- that logic
lives in evidence_builder.py. Resolver's only job is: given organized
evidence, produce a CanonicalProfile.
"""
import logging
from typing import List
from src.models.evidence_store import CandidateEvidenceStore
from src.models.canonical_profile import CanonicalProfile, Location, Links, Skill, Experience, Education
from src.models.provenance import Provenance
from src.models.confidence import Confidence
from src.policies import merge_policy, confidence_policy
from src.services.confidence_service import aggregate_overall_confidence
from src.utils.hash_utils import make_candidate_id

logger = logging.getLogger(__name__)


def _resolve_scalar(field: str, store: CandidateEvidenceStore):
    relevant = store.scalar_evidence.get(field, [])
    value, method, sources, winning_source = merge_policy.resolve_field(field, relevant)
    score = confidence_policy.score_for(method)
    reason = confidence_policy.reason_for(method)
    prov = Provenance(field=field, sources=sources, winning_source=winning_source, method=method)
    conf = Confidence(field=field, score=score, reason=reason)
    return value, prov, conf


def _resolve_skills(store: CandidateEvidenceStore) -> List[Skill]:
    skills = []
    for name in sorted(store.skills.keys()):
        srcs = store.sources_for_skill(name)
        method = "majority_agreement" if len(srcs) >= 2 else "single_source_only"
        skills.append(Skill(name=name, confidence=confidence_policy.score_for(method), sources=srcs))
    return skills


def _resolve_experience(store: CandidateEvidenceStore) -> List[Experience]:
    seen = set()
    out = []
    for obs in store.experience_evidence:
        if not isinstance(obs.value, dict):
            continue
        fp = (obs.value.get("company"), obs.value.get("title"), obs.value.get("start"))
        if fp not in seen:
            seen.add(fp)
            out.append(Experience(**obs.value))
    return out


def _resolve_education(store: CandidateEvidenceStore) -> List[Education]:
    seen = set()
    out = []
    for obs in store.education_evidence:
        if not isinstance(obs.value, dict):
            continue
        fp = (obs.value.get("institution"), obs.value.get("degree"))
        if fp not in seen:
            seen.add(fp)
            out.append(Education(**obs.value))
    return out


def resolve_one(store: CandidateEvidenceStore) -> CanonicalProfile:
    full_name, prov_name, conf_name = _resolve_scalar("full_name", store)
    email, prov_email, conf_email = _resolve_scalar("email", store)
    phone, prov_phone, conf_phone = _resolve_scalar("phone", store)
    company, prov_company, conf_company = _resolve_scalar("current_company", store)
    title, prov_title, conf_title = _resolve_scalar("title", store)
    headline, prov_headline, conf_headline = _resolve_scalar("headline", store)
    github_url, prov_gh, conf_gh = _resolve_scalar("github_url", store)

    github_login = github_url.rstrip("/").split("/")[-1] if isinstance(github_url, str) and github_url else None
    candidate_id = make_candidate_id(email, full_name, github_login)

    skills = _resolve_skills(store)
    experience = _resolve_experience(store)
    education = _resolve_education(store)

    provenance = [p for p in [prov_name, prov_email, prov_phone, prov_company, prov_title, prov_headline, prov_gh]
                  if p.method != "no_value_found"]
    for s in skills:
        provenance.append(Provenance(field=f"skill:{s.name}", sources=s.sources, winning_source=s.sources[0], method="union_across_sources"))

    confidences = [conf_name, conf_email, conf_phone, conf_company, conf_title, conf_headline, conf_gh]
    confidences += [Confidence(field=f"skill:{s.name}", score=s.confidence, reason="") for s in skills]
    overall_confidence = aggregate_overall_confidence(confidences)

    return CanonicalProfile(
        candidate_id=candidate_id,
        full_name=full_name,
        emails=[email] if email else [],
        phones=[phone] if phone else [],
        location=Location(),
        links=Links(github=github_url),
        headline=headline or title,
        years_experience=None,
        skills=skills,
        experience=experience,
        education=education,
        provenance=provenance,
        overall_confidence=overall_confidence,
    )


def resolve_all(stores: List[CandidateEvidenceStore]) -> List[CanonicalProfile]:
    return [resolve_one(store) for store in stores]
