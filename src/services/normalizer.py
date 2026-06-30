"""
Normalizer: applies per-field normalization to every Observation's raw_value,
producing normalized_value. Dispatch table keyed by field name -- adding a
new normalized field type means adding one entry here, nothing else changes
(Open/Closed).
"""
import logging
from typing import List
from src.models.observation import Observation
from src.utils.phone_utils import normalize_phone
from src.utils.date_utils import normalize_date_to_yyyymm
from src.utils.skill_mapper import canonicalize_skill

logger = logging.getLogger(__name__)


def _normalize_name(v):
    return v.strip() if isinstance(v, str) else v


def _normalize_email(v):
    return v.strip().lower() if isinstance(v, str) else v


def _normalize_text(v):
    return v.strip() if isinstance(v, str) else v


def _normalize_experience(v):
    if not isinstance(v, dict):
        return v
    return {
        "company": v.get("company"),
        "title": v.get("title"),
        "start": normalize_date_to_yyyymm(v.get("start")),
        "end": normalize_date_to_yyyymm(v.get("end")),  # None = ongoing OR unparseable, both safe as null
        "summary": v.get("summary"),
    }


def _normalize_education(v):
    if not isinstance(v, dict):
        return v
    end_year = v.get("end_year")
    try:
        end_year = int(end_year) if end_year not in (None, "") else None
    except (ValueError, TypeError):
        end_year = None
    return {
        "institution": v.get("institution"),
        "degree": v.get("degree"),
        "field": v.get("field"),
        "end_year": end_year,
    }


NORMALIZERS = {
    "full_name": _normalize_name,
    "email": _normalize_email,
    "phone": normalize_phone,
    "current_company": _normalize_text,
    "title": _normalize_text,
    "headline": _normalize_text,
    "skill": canonicalize_skill,
    "project": _normalize_text,
    "github_url": _normalize_text,
    "experience": _normalize_experience,
    "education": _normalize_education,
}


def normalize_all(observations: List[Observation]) -> List[Observation]:
    normalized = []
    for obs in observations:
        fn = NORMALIZERS.get(obs.field)
        if fn is None:
            # Unknown field type: pass through raw value rather than dropping it.
            normalized.append(obs.with_normalized(obs.raw_value))
            continue
        try:
            value = fn(obs.raw_value)
        except Exception as e:
            logger.warning(f"Normalizer: failed on field '{obs.field}' value '{obs.raw_value}' ({e}), dropping value to null")
            value = None
        normalized.append(obs.with_normalized(value))
    return normalized
