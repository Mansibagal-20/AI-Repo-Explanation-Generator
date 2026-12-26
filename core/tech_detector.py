"""
Stage 3: Detect Technologies
Deterministic parsing of manifest / config files. No LLM calls here.
"""
import json
import os
import re

MANIFEST_FILES = [
    "package.json", "requirements.txt", "pyproject.toml", "pom.xml",
    "build.gradle", "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "Gemfile", "go.mod", "Cargo.toml",
]
_MANIFEST_BY_LOWERCASE = {name.lower(): name for name in MANIFEST_FILES}


def manifest_name(filename: str):
    """Return the MANIFEST_FILES name that filename matches in any case, or None."""
    return _MANIFEST_BY_LOWERCASE.get(filename.lower())


FRAMEWORK_SIGNATURES = {
    "react": "React", "next": "Next.js", "vue": "Vue.js", "angular": "Angular",
    "svelte": "Svelte", "express": "Express.js", "fastapi": "FastAPI",
    "flask": "Flask", "django": "Django", "spring-boot-starter": "Spring Boot",
    "streamlit": "Streamlit", "axios": "Axios (HTTP client)",
    "mongoose": "Mongoose (MongoDB ODM)", "sequelize": "Sequelize (SQL ORM)",
    "sqlalchemy": "SQLAlchemy (SQL ORM)", "prisma": "Prisma (ORM)",
    "openai": "OpenAI API", "google-generativeai": "Google Gemini API",
    "anthropic": "Anthropic API", "langchain": "LangChain",
    "pg": "PostgreSQL client", "psycopg2": "PostgreSQL client",
    "mysql": "MySQL client", "pymongo": "MongoDB client",
    "redis": "Redis", "jsonwebtoken": "JWT auth", "passport": "Passport.js auth",
    "bcrypt": "bcrypt (password hashing)", "jest": "Jest (testing)",
    "pytest": "pytest (testing)", "mocha": "Mocha (testing)",
}


def _scan_text_for_signatures(text: str, found: dict, evidence_file: str):
    lower = text.lower()
    for sig, label in FRAMEWORK_SIGNATURES.items():
        if sig in lower:
            found.setdefault(label, set()).add(evidence_file)


def detect_technologies(root_dir: str, file_paths: list) -> dict:
    """
    Returns:
    {
      "languages": {"JavaScript": 42, "Python": 10, ...},
      "frameworks": {"React": ["frontend/package.json"], ...},
      "package_managers": [...],
      "has_docker": bool,
      "manifests_found": [...]
    }
    """
    languages = {}
    for p in file_paths:
        ext = os.path.splitext(p)[1].lower()
        if ext:
            languages[ext] = languages.get(ext, 0) + 1

    frameworks = {}
    manifests_found = []
    package_managers = set()
    has_docker = False

    for p in file_paths:
        base = manifest_name(os.path.basename(p))
        if base is None:
            continue
        full_path = os.path.join(root_dir, p)
        manifests_found.append(p)

        if base == "package.json":
            package_managers.add("npm/yarn (Node.js)")
        if base == "requirements.txt" or base == "pyproject.toml":
            package_managers.add("pip (Python)")
        if base == "pom.xml" or base == "build.gradle":
            package_managers.add("Maven/Gradle (Java)")
        if base == "Gemfile":
            package_managers.add("Bundler (Ruby)")
        if base == "go.mod":
            package_managers.add("Go modules")
        if base == "Cargo.toml":
            package_managers.add("Cargo (Rust)")
        if "docker" in base.lower():
            has_docker = True

        try:
            with open(full_path, "r", errors="ignore") as f:
                content = f.read(50_000)
        except OSError:
            continue

        _scan_text_for_signatures(content, frameworks, p)

        if base == "package.json":
            try:
                data = json.loads(content)
                deps = {}
                deps.update(data.get("dependencies", {}))
                deps.update(data.get("devDependencies", {}))
                for dep_name in deps:
                    for sig, label in FRAMEWORK_SIGNATURES.items():
                        if sig in dep_name.lower():
                            frameworks.setdefault(label, set()).add(p)
            except json.JSONDecodeError:
                pass

    return {
        "languages": languages,
        "frameworks": {k: sorted(v) for k, v in frameworks.items()},
        "package_managers": sorted(package_managers),
        "has_docker": has_docker,
        "manifests_found": manifests_found,
    }
