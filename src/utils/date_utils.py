"""
Date normalization to canonical YYYY-MM format used throughout the profile
(experience.start/end, etc). Dependency-free for the same reason as
phone_utils.py -- no network install required.

Policy: unparseable dates return None, never a guessed value.
"""
import re
from typing import Optional

MONTHS = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}


def normalize_date_to_yyyymm(raw: Optional[str]) -> Optional[str]:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s or s.lower() in {"present", "current", "ongoing", "now"}:
        return None  # caller treats missing end date as "current", not as a value

    # Already YYYY-MM or YYYY-MM-DD
    m = re.match(r"^(\d{4})-(\d{2})(-\d{2})?$", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}"

    # "Jan 2024", "January 2024", "Jan-2024", "Jan, 2024"
    m = re.match(r"^([A-Za-z]{3,9})[,\s-]+(\d{4})$", s)
    if m:
        mon = MONTHS.get(m.group(1)[:3].lower())
        if mon:
            return f"{m.group(2)}-{mon}"

    # "2024" alone -> assume January, but mark via caller's provenance as low-precision.
    m = re.match(r"^(\d{4})$", s)
    if m:
        return f"{m.group(1)}-01"

    # MM/YYYY or MM-YYYY
    m = re.match(r"^(\d{1,2})[/-](\d{4})$", s)
    if m and 1 <= int(m.group(1)) <= 12:
        return f"{m.group(2)}-{int(m.group(1)):02d}"

    return None
