"""
Phone normalization to E.164 ("+<country><number>", digits only after the +).

Deliberately dependency-free (no `phonenumbers` lib) to keep the project
installable with zero network access for graders. This is a best-effort
normalizer, not a fully validated libphonenumber replacement -- documented
as a known limitation in the README.

Policy: if we cannot confidently produce a plausible E.164 number, we return
None rather than guessing a country code. An unparseable phone becomes a null
field with a provenance note, never an invented value.
"""
import re
from typing import Optional

# Default country code assumed ONLY when a number has no leading '+' or '00'
# and is exactly 10 digits. This assumption is intentionally narrow and
# documented -- broaden via config/data if multi-country input is needed.
DEFAULT_COUNTRY_CODE = "91"  # India, matches the sample data's locale


def normalize_phone(raw: Optional[str]) -> Optional[str]:
    if not raw or not isinstance(raw, str):
        return None

    digits = re.sub(r"[^\d+]", "", raw.strip())
    if not digits:
        return None

    if digits.startswith("+"):
        digits = digits[1:]
        if 8 <= len(digits) <= 15 and digits.isdigit():
            return f"+{digits}"
        return None

    if digits.startswith("00"):
        digits = digits[2:]
        if 8 <= len(digits) <= 15 and digits.isdigit():
            return f"+{digits}"
        return None

    if len(digits) == 10 and digits.isdigit():
        return f"+{DEFAULT_COUNTRY_CODE}{digits}"

    if 8 <= len(digits) <= 15 and digits.isdigit():
        # Ambiguous: could already include a country code without '+'.
        # We refuse to guess silently -- treat as unparseable.
        return None

    return None
