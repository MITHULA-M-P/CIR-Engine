"""
Skill name canonicalization: a static alias map collapsing common variants
into one canonical display name. Deliberately a small, explicit dict rather
than fuzzy matching -- predictable and explainable beats clever-but-fragile,
per the assignment's "deterministic" constraint.
"""
from typing import Optional

_ALIASES = {
    "js": "JavaScript", "javascript": "JavaScript",
    "ts": "TypeScript", "typescript": "TypeScript",
    "py": "Python", "python": "Python", "python3": "Python",
    "java": "Java",
    "golang": "Go", "go": "Go",
    "c++": "C++", "cpp": "C++",
    "c#": "C#", "csharp": "C#",
    "k8s": "Kubernetes", "kubernetes": "Kubernetes",
    "docker": "Docker",
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL",
    "mongo": "MongoDB", "mongodb": "MongoDB",
    "react": "React", "reactjs": "React", "react.js": "React",
    "node": "Node.js", "nodejs": "Node.js", "node.js": "Node.js",
    "ml": "Machine Learning", "machine learning": "Machine Learning",
    "ai": "Artificial Intelligence",
    "aws": "AWS", "amazon web services": "AWS",
    "sql": "SQL",
    "kafka": "Kafka",
    "redis": "Redis",
    "rabbitmq": "RabbitMQ",
}


def canonicalize_skill(raw: Optional[str]) -> Optional[str]:
    if not raw or not isinstance(raw, str):
        return None
    key = raw.strip().lower()
    if not key:
        return None
    if key in _ALIASES:
        return _ALIASES[key]
    # Fallback: title-case unknown skills rather than dropping them --
    # an unmapped skill is still real evidence, just not yet in our taxonomy.
    return raw.strip().title() if not raw.isupper() else raw.strip()
