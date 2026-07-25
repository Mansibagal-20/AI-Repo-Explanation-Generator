"""
Stage 13: Secret Handling
Basic regex-based secret detection. Values are NEVER included in output,
only the fact that something matching a secret pattern was found.
"""
import os
import re

SECRET_PATTERNS = {
    "OpenAI API key": re.compile(r"sk-[a-zA-Z0-9]{20,}"),
    "Generic AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Google API key": re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    "Private key block": re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
    "Generic bearer token": re.compile(r"(?i)bearer\s+[a-z0-9\-_\.]{20,}"),
    "Database URL with credentials": re.compile(r"(?i)(postgres|mysql|mongodb)(\+\w+)?://[^:\s]+:[^@\s]+@"),
    "Env-style secret assignment": re.compile(
        r"(?im)^\s*(API_KEY|SECRET_KEY|ACCESS_TOKEN|PASSWORD|DATABASE_URL|PRIVATE_KEY)\s*=\s*['\"]?[^\s'\"]{6,}"
    ),
}

MAX_READ_BYTES = 200_000
LIKELY_ENV_FILES = {".env", ".env.local", ".env.production", ".env.development"}


def scan_for_secrets(root_dir: str, file_paths: list) -> list:
    """Returns list of dicts: {file, type, note} -- never the actual value."""
    findings = []
    for rel_path in file_paths:
        base = os.path.basename(rel_path)
        ext = os.path.splitext(rel_path)[1].lower()
        if ext not in {".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".yml", ".yaml", ".env", ""} \
                and base not in LIKELY_ENV_FILES:
            continue
        full_path = os.path.join(root_dir, rel_path)
        try:
            with open(full_path, "r", errors="ignore") as f:
                content = f.read(MAX_READ_BYTES)
        except OSError:
            continue

        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(content):
                findings.append({
                    "file": rel_path,
                    "type": label,
                    "note": f"A value matching the pattern for '{label}' was detected. "
                            f"The actual value has been removed from all generated output.",
                })
    return findings


def redact(text: str) -> str:
    """Belt-and-braces redaction pass applied to any text before it is written to output."""
    redacted = text
    for label, pattern in SECRET_PATTERNS.items():
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted
