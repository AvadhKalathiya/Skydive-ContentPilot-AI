import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def create_backup(
    db_path: Path = Path("data/database/contentpilot.db"),
    workspace_dir: Path = Path("data/workspaces"),
    backup_root: Path = Path("data/backups"),
) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = backup_root / f"backup_{ts}"
    dest.mkdir(parents=True, exist_ok=True)

    db_backed_up = False
    if db_path.exists():
        dst_db = dest / "contentpilot.db"
        with sqlite3.connect(db_path) as src_conn, sqlite3.connect(dst_db) as dst_conn:
            src_conn.backup(dst_conn)
        db_backed_up = True

    ws_backed_up = False
    if workspace_dir.exists():
        shutil.copytree(workspace_dir, dest / "workspaces", dirs_exist_ok=True)
        ws_backed_up = True

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "version": "0.1.0",
        "database_included": db_backed_up,
        "workspaces_included": ws_backed_up,
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return dest


if __name__ == "__main__":
    out = create_backup()
    print(f"Backup created at: {out}")
