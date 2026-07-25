"""
Stage 5: Extract Basic Relationships
Deterministic regex-based extraction of imports, routes, HTTP calls.
"""
import os
import re

IMPORT_PATTERNS = [
    re.compile(r"^\s*import\s+.*?from\s+['\"](.+?)['\"]", re.MULTILINE),   # JS/TS
    re.compile(r"^\s*const\s+.*?=\s*require\(['\"](.+?)['\"]\)", re.MULTILINE),  # CJS
    re.compile(r"^\s*from\s+([\w\.]+)\s+import", re.MULTILINE),           # Python
    re.compile(r"^\s*import\s+([\w\.]+)", re.MULTILINE),                  # Python
]

ROUTE_PATTERNS = [
    # Express / FastAPI / Flask style: app.get('/x'), router.post("/x"), @app.get("/x")
    re.compile(r"(?:app|router)\.(get|post|put|delete|patch)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE),
    re.compile(r"@\w+\.(get|post|put|delete|patch)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE),
]

HTTP_CALL_PATTERNS = [
    re.compile(r"axios\.(get|post|put|delete|patch)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE),
    re.compile(r"fetch\(\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"requests\.(get|post|put|delete|patch)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE),
]

MAX_READ_BYTES = 200_000


def extract_relationships(root_dir: str, file_paths: list) -> list:
    """Returns list of dicts: {source, relationship, target, evidence}"""
    relationships = []

    for rel_path in file_paths:
        ext = os.path.splitext(rel_path)[1].lower()
        if ext not in {".py", ".js", ".jsx", ".ts", ".tsx"}:
            continue
        full_path = os.path.join(root_dir, rel_path)
        try:
            with open(full_path, "r", errors="ignore") as f:
                content = f.read(MAX_READ_BYTES)
        except OSError:
            continue

        for pattern in IMPORT_PATTERNS:
            for m in pattern.finditer(content):
                target = m.group(1)
                if target and not target.startswith((".", "/")) and "." not in target[:1]:
                    # likely a third-party package import, still useful evidence
                    pass
                relationships.append({
                    "source": rel_path,
                    "relationship": "imports",
                    "target": target,
                    "evidence": m.group(0).strip()[:160],
                })

        for pattern in ROUTE_PATTERNS:
            for m in pattern.finditer(content):
                method, route = m.group(1), m.group(2)
                relationships.append({
                    "source": rel_path,
                    "relationship": "declares_route",
                    "target": f"{method.upper()} {route}",
                    "evidence": m.group(0).strip()[:160],
                })

        for pattern in HTTP_CALL_PATTERNS:
            for m in pattern.finditer(content):
                groups = m.groups()
                target = groups[-1]
                relationships.append({
                    "source": rel_path,
                    "relationship": "calls_api",
                    "target": target,
                    "evidence": m.group(0).strip()[:160],
                })

    return relationships
