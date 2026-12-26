"""
Stage 1: Extract Repository
Stage 2: Build File Inventory
"""
import os
import shutil
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .tech_detector import manifest_name

# Folders we never want to analyse
IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".next", ".nuxt", "coverage", ".pytest_cache", ".idea", ".vscode",
    "target", "vendor", ".mypy_cache", ".tox", "egg-info", ".cache",
}

# Extensions we treat as "code-ish" and worth inventorying
LANGUAGE_BY_EXT = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript (JSX)",
    ".ts": "TypeScript", ".tsx": "TypeScript (TSX)", ".java": "Java",
    ".go": "Go", ".rb": "Ruby", ".php": "PHP", ".rs": "Rust",
    ".c": "C", ".cpp": "C++", ".cs": "C#", ".html": "HTML", ".css": "CSS",
    ".scss": "SCSS", ".sql": "SQL", ".json": "JSON", ".yaml": "YAML",
    ".yml": "YAML", ".md": "Markdown", ".sh": "Shell", ".env": "Env",
    ".dockerfile": "Docker",
}

CATEGORY_HINTS = [
    ("route", "backend_route"), ("controller", "backend_controller"),
    ("service", "backend_service"), ("model", "data_model"),
    ("schema", "data_model"), ("component", "frontend_component"),
    ("page", "frontend_page"), ("api", "api_client_or_route"),
    ("auth", "authentication"), ("prompt", "ai_prompt"),
    ("agent", "ai_agent"), ("test", "test"), ("config", "configuration"),
    ("docker", "infrastructure"), ("migration", "database_migration"),
]

MAX_FILE_BYTES = 400_000  # skip reading huge files into memory for summaries


@dataclass
class FileRecord:
    path: str
    extension: str
    language: str
    size: int
    category: str
    included: bool = True


@dataclass
class ProjectInventory:
    project_id: str
    root_dir: str
    files: list = field(default_factory=list)  # list[FileRecord]

    def as_dicts(self):
        return [f.__dict__ for f in self.files]


def _guess_category(rel_path: str) -> str:
    lower = rel_path.lower()
    for hint, category in CATEGORY_HINTS:
        if hint in lower:
            return category
    return "other"


def extract_repository(zip_bytes: bytes, workdir: str) -> ProjectInventory:
    """Stage 1 + 2. Raises ValueError with a clear message on bad input."""
    project_id = uuid.uuid4().hex[:10]
    project_dir = os.path.join(workdir, project_id)
    os.makedirs(project_dir, exist_ok=True)

    zip_path = os.path.join(project_dir, "upload.zip")
    with open(zip_path, "wb") as f:
        f.write(zip_bytes)

    extract_dir = os.path.join(project_dir, "extracted")
    try:
        with zipfile.ZipFile(zip_path) as zf:
            # basic zip-bomb guard
            total = sum(i.file_size for i in zf.infolist())
            if total > 500 * 1024 * 1024:
                raise ValueError("Extracted content would exceed 500MB. Please upload a smaller repository.")
            zf.extractall(extract_dir)
    except zipfile.BadZipFile:
        raise ValueError("The uploaded file is not a valid ZIP archive.")

    # Detect repository root: if extraction produced a single top-level folder, descend into it
    entries = [e for e in os.listdir(extract_dir) if not e.startswith("__MACOSX")]
    root_dir = extract_dir
    if len(entries) == 1 and os.path.isdir(os.path.join(extract_dir, entries[0])):
        root_dir = os.path.join(extract_dir, entries[0])

    files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
        for fname in filenames:
            full_path = os.path.join(dirpath, fname)
            rel_path = os.path.relpath(full_path, root_dir).replace(os.sep, "/")
            # pathlib treats dotfiles like ".env" as having NO suffix, so handle them explicitly
            if fname.startswith(".") and fname.count(".") == 1:
                ext = fname.lower()
            else:
                ext = Path(fname).suffix.lower() or ""
            try:
                size = os.path.getsize(full_path)
            except OSError:
                continue
            language = LANGUAGE_BY_EXT.get(ext, "Other")
            is_env_file = fname.lower().startswith(".env")
            included = ext in LANGUAGE_BY_EXT or is_env_file or fname.lower() in (
                "dockerfile", "makefile", "readme", "readme.md"
            ) or manifest_name(fname) is not None  # the tech detector needs every manifest it can read
            files.append(FileRecord(
                path=rel_path,
                extension=ext or fname,
                language=language,
                size=size,
                category=_guess_category(rel_path),
                included=included,
            ))

    if not files:
        raise ValueError("No readable files were found after extraction. Check that the ZIP contains your repository.")

    return ProjectInventory(project_id=project_id, root_dir=root_dir, files=files)


def cleanup_project(workdir: str, project_id: str):
    project_dir = os.path.join(workdir, project_id)
    shutil.rmtree(project_dir, ignore_errors=True)
