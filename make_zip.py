from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

project_dir = Path(__file__).resolve().parent
zip_path = project_dir.parent / "AskMeAI.zip"

excluded_dirs = {
    ".venv",
    "venv",
    "__pycache__",
    ".git",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".cache",
    "node_modules",
    "dist",
    "build",
}

excluded_files = {
    ".env",
    ".env.local",
    ".env.production",
    "make_zip.py",
}

excluded_extensions = {
    ".pyc",
    ".pyo",
    ".log",
}

with ZipFile(zip_path, "w", ZIP_DEFLATED) as zip_file:
    for path in project_dir.rglob("*"):
        if not path.is_file():
            continue

        relative_path = path.relative_to(project_dir)

        if any(part in excluded_dirs for part in relative_path.parts):
            continue

        if path.name in excluded_files:
            continue

        if path.suffix.lower() in excluded_extensions:
            continue

        zip_file.write(path, relative_path)

print(f"Created archive: {zip_path}")
