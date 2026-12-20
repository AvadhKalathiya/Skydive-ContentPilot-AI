import os
import re
from pathlib import Path


SAFE_SEGMENT_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def find_cached_chromium() -> str | None:
    """Locate a locally cached Playwright Chromium binary without hardcoded user paths."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    base_dir = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    ms_playwright = base_dir / "ms-playwright"
    if not ms_playwright.exists():
        return None
    for candidate in sorted(ms_playwright.glob("chromium-*/chrome-win*/chrome.exe"), reverse=True):
        if candidate.is_file():
            return str(candidate)
    return None


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename to a safe basename without path separators."""
    base = Path(filename).name.strip()
    cleaned = SAFE_SEGMENT_RE.sub("_", base).strip("._")
    return cleaned or "file"


class WorkspaceManager:
    """Enforces workspace-scoped paths and prevents path traversal or symlink escape."""

    def __init__(self, workspace_root: Path, temp_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.temp_root = temp_root.resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)

    def resolve_safe_path(self, relative_path: str, base_root: Path | None = None) -> Path:
        root = (base_root or self.workspace_root).resolve()
        if Path(relative_path).is_absolute():
            raise ValueError("Absolute paths are not permitted")
        candidate = (root / relative_path).resolve()
        if not candidate.is_relative_to(root):
            raise ValueError("Path traversal outside workspace root is not permitted")
        return candidate

    def ensure_project_dir(self, project_id: str) -> Path:
        rel = f"projects/project_{sanitize_filename(project_id)}"
        project_dir = self.resolve_safe_path(rel)
        (project_dir / "tasks").mkdir(parents=True, exist_ok=True)
        return project_dir

    def ensure_task_dir(self, project_id: str, task_id: str) -> Path:
        rel = f"projects/project_{sanitize_filename(project_id)}/tasks/task_{sanitize_filename(task_id)}"
        task_dir = self.resolve_safe_path(rel)
        for sub in ("00_Input", "01_Research", "02_Content", "03_Designs", "04_Final_Report", "99_Temp"):
            (task_dir / sub).mkdir(parents=True, exist_ok=True)
        return task_dir
