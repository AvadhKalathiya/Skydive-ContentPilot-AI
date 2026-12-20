"""Optional Windows Startup registration manager (disabled by default)."""

import os
from pathlib import Path


STARTUP_FILENAME = "SkydiveContentPilotAssistant.cmd"


def default_startup_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


class WindowsStartupManager:
    """Manages an opt-in Windows Startup launcher script only with explicit user permission."""

    def __init__(self, project_root: Path, startup_dir: Path | None = None) -> None:
        self.project_root = project_root
        self.startup_dir = startup_dir or default_startup_dir()

    @property
    def startup_file(self) -> Path:
        return self.startup_dir / STARTUP_FILENAME

    def is_enabled(self) -> bool:
        return self.startup_file.exists()

    def enable(self, start_minimized: bool = True) -> Path:
        self.startup_dir.mkdir(parents=True, exist_ok=True)
        python_exe = self.project_root / "backend" / ".venv" / "Scripts" / "pythonw.exe"
        if not python_exe.exists():
            python_exe = self.project_root / "backend" / ".venv" / "Scripts" / "python.exe"
        flag = " --minimized" if start_minimized else ""
        script = (
            "@echo off\r\n"
            f'cd /d "{self.project_root}"\r\n'
            f'start "" "{python_exe}" -m desktop.floating_assistant{flag}\r\n'
        )
        self.startup_file.write_text(script, encoding="utf-8")
        return self.startup_file

    def disable(self) -> bool:
        if self.startup_file.exists():
            self.startup_file.unlink()
            return True
        return False
