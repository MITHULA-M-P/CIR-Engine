"""
EvidenceBuilder: turns a flat List[Observation] into one CandidateEvidenceStore
per candidate. This is where the identity-matching logic lives (moved out of
resolver.py, which now only consumes already-built EvidenceStores and decides
winners -- it no longer does any grouping itself).

Match-key strategy (see design doc / README "Merge / conflict resolution"):
  1. Primary key: normalized email, where available.
  2. Same-row observations without their own email are linked via the row's
     full_name (so a CSV row's phone/company join the same group as its email).
  3. Sources with no email at all (e.g. GitHub) are bridged into an existing
     email-anchored group by exact normalized full_name match.
  4. No match found anywhere -> becomes its own (correctly separate) candidate,
     rather than risking an incorrect merge. No fuzzy/ML matching -- deliberately
     simple and explainable.
"""
from collections import defaultdict
from typing import List, Dict
from src.models.observation import Observation
from src.models.evidence_store import CandidateEvidenceStore


def _norm_key(s: str) -> str:
    return " ".join(s.strip().lower().split())


def build_evidence_stores(observations: List[Observation]) -> List[CandidateEvidenceStore]:
    # Pass 1: source_record -> email key, for records that directly have an email.
    record_to_key: Dict[tuple, str] = {}
    for obs in observations:
        if obs.field == "email" and isinstance(obs.value, str) and obs.value and obs.source_record_id:
            record_to_key[(obs.source, obs.source_record_id)] = _norm_key(obs.value)

    # Pass 2: normalized full_name -> email key, for names seen on an email-anchored record.
    name_to_email_key: Dict[str, str] = {}
    for obs in observations:
        if obs.field == "full_name" and isinstance(obs.value, str) and obs.value:
            rk = (obs.source, obs.source_record_id)
            if rk in record_to_key:
                name_to_email_key[_norm_key(obs.value)] = record_to_key[rk]

    name_fallback_keys: Dict[str, str] = {}
    groups: Dict[str, List[Observation]] = defaultdict(list)

    for obs in observations:
        record_key = (obs.source, obs.source_record_id)
        if record_key in record_to_key:
            group_key = record_to_key[record_key]
        elif obs.field == "full_name" and isinstance(obs.value, str) and obs.value and _norm_key(obs.value) in name_to_email_key:
            group_key = name_to_email_key[_norm_key(obs.value)]
        elif obs.field == "full_name" and isinstance(obs.value, str) and obs.value:
            group_key = name_fallback_keys.setdefault(_norm_key(obs.value), f"name:{_norm_key(obs.value)}")
        else:
            group_key = f"unmatched:{obs.source}:{obs.source_record_id}"
        groups[group_key].append(obs)

    # Pass 3: re-home "unmatched:" buckets whose record also produced a
    # full_name observation that resolves to a known group (handles GitHub,
    # where full_name and skill/project observations share a record_id but
    # are processed in array order before the name match is known).
    record_resolved_key: Dict[tuple, str] = {}
    for obs in observations:
        if obs.field == "full_name" and isinstance(obs.value, str) and obs.value:
            rk = (obs.source, obs.source_record_id)
            nk = _norm_key(obs.value)
            if rk in record_to_key:
                record_resolved_key[rk] = record_to_key[rk]
            elif nk in name_to_email_key:
                record_resolved_key[rk] = name_to_email_key[nk]
            elif nk in name_fallback_keys:
                record_resolved_key[rk] = name_fallback_keys[nk]

    final_groups: Dict[str, List[Observation]] = defaultdict(list)
    for key, obs_list in groups.items():
        if key.startswith("unmatched:"):
            sample = obs_list[0]
            rk = (sample.source, sample.source_record_id)
            target_key = record_resolved_key.get(rk, key)
        else:
            target_key = key
        final_groups[target_key].extend(obs_list)

    stores = []
    for candidate_key, obs_list in final_groups.items():
        store = CandidateEvidenceStore(candidate_key=candidate_key)
        for obs in obs_list:
            store.add(obs)
        stores.append(store)
    return stores
