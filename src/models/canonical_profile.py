"""
CanonicalProfile: the fixed internal record shape, matching the assignment's
default output schema (see Eightfold spec image). This is the ONE thing the
resolver builds, and the ONE thing the projector reads from. It is never
mutated after construction -- it's the trusted source of truth that all
custom-config outputs are derived from via projection, never edited directly.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from .provenance import Provenance
from .confidence import Confidence


@dataclass
class Skill:
    name: str
    confidence: float
    sources: List[str]


@dataclass
class Experience:
    company: Optional[str] = None
    title: Optional[str] = None
    start: Optional[str] = None   # YYYY-MM
    end: Optional[str] = None     # YYYY-MM or None for current
    summary: Optional[str] = None


@dataclass
class Education:
    institution: Optional[str] = None
    degree: Optional[str] = None
    field: Optional[str] = None
    end_year: Optional[int] = None


@dataclass
class Location:
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None  # ISO-3166 alpha-2


@dataclass
class Links:
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    other: List[str] = field(default_factory=list)


@dataclass
class CanonicalProfile:
    candidate_id: str
    full_name: Optional[str] = None
    emails: List[str] = field(default_factory=list)
    phones: List[str] = field(default_factory=list)
    location: Location = field(default_factory=Location)
    links: Links = field(default_factory=Links)
    headline: Optional[str] = None
    years_experience: Optional[float] = None
    skills: List[Skill] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    provenance: List[Provenance] = field(default_factory=list)
    overall_confidence: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Full internal representation, including provenance. The projector
        uses this as the source it reads `from` paths against."""
        return {
            "candidate_id": self.candidate_id,
            "full_name": self.full_name,
            "emails": list(self.emails),
            "phones": list(self.phones),
            "location": asdict(self.location),
            "links": asdict(self.links),
            "headline": self.headline,
            "years_experience": self.years_experience,
            "skills": [asdict(s) for s in self.skills],
            "experience": [asdict(e) for e in self.experience],
            "education": [asdict(e) for e in self.education],
            "provenance": [p.to_dict() for p in self.provenance],
            "overall_confidence": round(self.overall_confidence, 2),
        }
