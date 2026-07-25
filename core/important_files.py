"""
Stage 4: Identify Important Files
Deterministic heuristic scoring - no LLM call needed here.
"""
import os

ENTRY_POINT_NAMES = {
    "main.py", "app.py", "index.js", "index.ts", "server.js", "server.ts",
    "app.js", "app.ts", "manage.py", "wsgi.py", "asgi.py", "__init__.py",
}

HIGH_VALUE_HINTS = [
    "route", "controller", "service", "model", "schema", "page", "component",
    "api", "auth", "prompt", "agent", "config", "settings", "readme",
    "dockerfile", "docker-compose",
]

LOW_VALUE_DIRS = ("test", "tests", "__tests__", "spec", "mock", "fixture", "example", "docs")


def score_file(path: str, size: int) -> int:
    lower = path.lower()
    base = os.path.basename(lower)
    score = 0

    if base in ENTRY_POINT_NAMES:
        score += 5
    for hint in HIGH_VALUE_HINTS:
        if hint in lower:
            score += 3
            break
    if any(part in lower for part in LOW_VALUE_DIRS):
        score -= 4
    depth = path.count("/")
    score -= max(0, depth - 3)  # slight penalty for very deeply nested files
    if 0 < size < 20_000:
        score += 1
    if size == 0:
        score -= 2
    return score


def identify_important_files(file_records: list, top_n: int = 20) -> list:
    """file_records: list of dicts with path/size/included."""
    scored = []
    for rec in file_records:
        if not rec.get("included"):
            continue
        s = score_file(rec["path"], rec.get("size", 0))
        scored.append((s, rec))
    scored.sort(key=lambda t: t[0], reverse=True)
    return [rec for s, rec in scored[:top_n] if s > 0] or [rec for s, rec in scored[:top_n]]
