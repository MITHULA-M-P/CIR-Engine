"""
ATSReader: semi-structured source. Per the assignment, the ATS JSON blob has
its OWN field naming that does not match our canonical names, so this reader
does the field-name translation that CSVReader didn't need to.

Assumed ATS shape (documented here since there's no universal ATS schema):
{
  "candidate": {
    "fullName": "...",
    "contact": {"emailAddress": "...", "mobile": "..."},
    "employer": "...",
    "role": "...",
    "skillset": ["...", "..."],
    "workHistory": [{"employer": "...", "role": "...", "from": "...", "to": "..."}],
    "schools": [{"name": "...", "qualification": "...", "fieldOfStudy": "...", "gradYear": ...}]
  }
}
Any missing nested key is treated as absent, not an error.
"""
import json
import logging
from typing import List, Any, Optional
from src.readers.source_reader import SourceReader
from src.models.observation import Observation

logger = logging.getLogger(__name__)


def _get(d: Any, *path, default=None):
    cur = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur if cur not in ("", None) else default


class ATSReader(SourceReader):
    source_name = "ats"

    def __init__(self, filepath: str):
        self.filepath = filepath

    def read(self) -> List[Observation]:
        try:
            with open(self.filepath, encoding="utf-8") as f:
                blob = json.load(f)
        except FileNotFoundError:
            logger.warning(f"ATSReader: file not found '{self.filepath}', treating source as empty")
            return []
        except json.JSONDecodeError as e:
            logger.warning(f"ATSReader: malformed JSON in '{self.filepath}' ({e}), treating source as empty")
            return []
        except Exception as e:
            logger.warning(f"ATSReader: unexpected error reading '{self.filepath}' ({e}), treating source as empty")
            return []

        cand = blob.get("candidate") if isinstance(blob, dict) else None
        if not isinstance(cand, dict):
            logger.warning(f"ATSReader: '{self.filepath}' missing top-level 'candidate' object, treating as empty")
            return []

        record_id = _get(cand, "id") or "ats_record"
        obs: List[Observation] = []

        def add(field, value, method):
            if value not in (None, "", []):
                obs.append(Observation(field=field, raw_value=value, source=self.source_name,
                                        source_record_id=str(record_id), method=method))

        add("full_name", _get(cand, "fullName"), "ats_json:candidate.fullName")
        add("email", _get(cand, "contact", "emailAddress"), "ats_json:candidate.contact.emailAddress")
        add("phone", _get(cand, "contact", "mobile"), "ats_json:candidate.contact.mobile")
        add("current_company", _get(cand, "employer"), "ats_json:candidate.employer")
        add("title", _get(cand, "role"), "ats_json:candidate.role")

        for skill in _get(cand, "skillset", default=[]) or []:
            add("skill", skill, "ats_json:candidate.skillset[]")

        for job in _get(cand, "workHistory", default=[]) or []:
            if isinstance(job, dict):
                add("experience", {
                    "company": job.get("employer"),
                    "title": job.get("role"),
                    "start": job.get("from"),
                    "end": job.get("to"),
                }, "ats_json:candidate.workHistory[]")

        for school in _get(cand, "schools", default=[]) or []:
            if isinstance(school, dict):
                add("education", {
                    "institution": school.get("name"),
                    "degree": school.get("qualification"),
                    "field": school.get("fieldOfStudy"),
                    "end_year": school.get("gradYear"),
                }, "ats_json:candidate.schools[]")

        return obs
