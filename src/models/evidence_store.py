"""
CandidateEvidenceStore: pure data model. Groups every Observation seen for one
candidate by field (and, for repeated fields like skills/projects, by value),
BEFORE any resolution decision is made. This is the shared "what did we see"
representation that both the Resolver (decides what wins) and the
VerificationSummary analyzer (explains what was seen) read from -- so neither
has to re-derive groupings from a flat Observation list independently.

This file contains NO decision logic (no merge policy, no confidence scoring).
It only organizes. See services/evidence_builder.py for how it's constructed,
and services/resolver.py / analyzers/verification_summary.py for how it's consumed.
"""
from dataclasses import dataclass, field
from typing import Dict, List
from src.models.observation import Observation

# Fields that occur once per candidate (name, email, phone, ...) vs fields
# that occur many times with distinct values (skills, projects).
SCALAR_FIELDS = {"full_name", "email", "phone", "current_company", "title", "headline", "github_url"}
REPEATED_VALUE_FIELDS = {"skill", "project"}          # grouped by value -> list[Observation]
REPEATED_RECORD_FIELDS = {"experience", "education"}   # not deduped here, just collected


@dataclass
class CandidateEvidenceStore:
    candidate_key: str

    # field_name -> all Observations seen for that scalar field across sources
    scalar_evidence: Dict[str, List[Observation]] = field(default_factory=dict)

    # skill/project name -> all Observations that mentioned it
    skills: Dict[str, List[Observation]] = field(default_factory=dict)
    projects: Dict[str, List[Observation]] = field(default_factory=dict)

    # raw lists -- experience/education entries are dicts, not simple values,
    # so they are not value-grouped here; resolver/dedup logic stays a resolver concern.
    experience_evidence: List[Observation] = field(default_factory=list)
    education_evidence: List[Observation] = field(default_factory=list)

    def add(self, obs: Observation) -> None:
        if obs.field in SCALAR_FIELDS:
            self.scalar_evidence.setdefault(obs.field, []).append(obs)
        elif obs.field == "skill" and obs.value:
            self.skills.setdefault(obs.value, []).append(obs)
        elif obs.field == "project" and obs.value:
            self.projects.setdefault(obs.value, []).append(obs)
        elif obs.field == "experience":
            self.experience_evidence.append(obs)
        elif obs.field == "education":
            self.education_evidence.append(obs)
        # Unknown field types are silently ignored here -- normalizer already
        # logs unknown fields; the evidence store only needs to organize known shapes.

    def sources_for_skill(self, name: str) -> List[str]:
        return sorted({o.source for o in self.skills.get(name, [])})

    def sources_for_project(self, name: str) -> List[str]:
        return sorted({o.source for o in self.projects.get(name, [])})
