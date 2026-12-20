import json
import shutil
import sqlite3
import sys
from pathlib import Path


def restore_backup(
    backup_dir: Path,
    db_path: Path = Path("data/database/contentpilot.db"),
    workspace_dir: Path = Path("data/workspaces"),
) -> dict:
    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest.json in {backup_dir}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    src_db = backup_dir / "contentpilot.db"
    if src_db.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(src_db) as src_conn, sqlite3.connect(db_path) as dst_conn:
            src_conn.backup(dst_conn)
        with sqlite3.connect(db_path) as check_conn:
            res = check_conn.execute("PRAGMA integrity_check;").fetchone()
            if not res or res[0] != "ok":
                raise RuntimeError(f"Restored database integrity check failed: {res}")

    src_ws = backup_dir / "workspaces"
    if src_ws.exists():
        workspace_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src_ws, workspace_dir, dirs_exist_ok=True)

    return {"restored_from": str(backup_dir), "manifest": manifest, "integrity": "ok"}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/restore.py <backup_dir>")
        raise SystemExit(1)
    result = restore_backup(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
