import zipfile
from pathlib import Path

EXCLUDE_PARTS = {
    ".venv",
    "venv",
    "node_modules",
    ".next",
    "out",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "data",
    "test-results",
    "playwright-report",
    "browser_profiles",
}

EXCLUDE_FILES = {".env", "storage-state.json"}


def build_release_zip(root: Path = Path(".")) -> Path:
    root = root.resolve()
    dist_dir = root / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dist_dir / "Skydive-ContentPilot-AI-v0.1.0-rc1-local.zip"

    count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in EXCLUDE_PARTS for part in rel.parts):
                continue
            if rel.name in EXCLUDE_FILES or rel.name.startswith(".env.") and rel.name != ".env.example":
                continue
            if rel.suffix in {".db", ".sqlite", ".sqlite3", ".log", ".pyc"}:
                continue
            zf.write(path, arcname=rel.as_posix())
            count += 1

    print(f"Created {zip_path} ({count} files, {zip_path.stat().st_size} bytes)")
    return zip_path


if __name__ == "__main__":
    build_release_zip()
