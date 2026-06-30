"""
Deterministic candidate_id generation. Same inputs must always produce the
same id (assignment's "deterministic & explainable" constraint) -- so we hash
a normalized identity key rather than using a random uuid or row counter.
"""
import hashlib
from typing import Optional


def make_candidate_id(primary_email: Optional[str], full_name: Optional[str],
                       github_login: Optional[str] = None) -> str:
    """
    Priority for the identity key: normalized email > name+github > name alone.
    Falls back to a hash of whatever identity fragments are available so a
    candidate_id is always produced, even for sparse records.
    """
    if primary_email:
        key = f"email:{primary_email.strip().lower()}"
    elif full_name and github_login:
        key = f"name_github:{full_name.strip().lower()}:{github_login.strip().lower()}"
    elif full_name:
        key = f"name:{full_name.strip().lower()}"
    elif github_login:
        key = f"github:{github_login.strip().lower()}"
    else:
        key = "unknown_candidate"

    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    return f"cand_{digest}"
