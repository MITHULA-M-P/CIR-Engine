"""
CSVReader: structured source. Expects a recruiter CSV export with columns
roughly matching: name, email, phone, current_company, title (per assignment
spec). Column names are matched case-insensitively with a small alias map so
minor header variations don't break ingestion.
"""
import csv
import logging
from typing import List
from src.readers.source_reader import SourceReader
from src.models.observation import Observation

logger = logging.getLogger(__name__)

COLUMN_ALIASES = {
    "name": "full_name", "full_name": "full_name", "candidate_name": "full_name",
    "email": "email", "email_address": "email",
    "phone": "phone", "phone_number": "phone", "mobile": "phone",
    "current_company": "current_company", "company": "current_company",
    "title": "title", "current_title": "title", "job_title": "title",
}


class CSVReader(SourceReader):
    source_name = "csv"

    def __init__(self, filepath: str):
        self.filepath = filepath

    def read(self) -> List[Observation]:
        observations: List[Observation] = []
        try:
            with open(self.filepath, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    logger.warning(f"CSVReader: '{self.filepath}' has no header row, skipping")
                    return []

                normalized_headers = {
                    h: COLUMN_ALIASES.get(h.strip().lower()) for h in reader.fieldnames
                }

                for i, row in enumerate(reader):
                    record_id = f"csv_row_{i}"
                    for raw_header, value in row.items():
                        canon_field = normalized_headers.get(raw_header)
                        if not canon_field or value is None or str(value).strip() == "":
                            continue
                        observations.append(Observation(
                            field=canon_field,
                            raw_value=str(value).strip(),
                            source=self.source_name,
                            source_record_id=record_id,
                            method=f"csv_column:{raw_header}",
                        ))
        except FileNotFoundError:
            logger.warning(f"CSVReader: file not found '{self.filepath}', treating source as empty")
            return []
        except Exception as e:
            logger.warning(f"CSVReader: failed to parse '{self.filepath}' ({e}), treating source as empty")
            return []

        return observations
