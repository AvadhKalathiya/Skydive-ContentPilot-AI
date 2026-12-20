# Backup & Restore Guide

SQLite metadata (`contentpilot.db`) and workspace files (`data/workspaces/`) must be backed up together as one consistent snapshot. Never raw-copy a live WAL-mode SQLite file while writes are active.

## Create a Backup
```powershell
.\backend\.venv\Scripts\python.exe scripts\backup.py
```
This uses SQLite's online `.backup()` API and copies `workspaces/` into `data/backups/backup_<timestamp>/` with a `manifest.json`.

## Restore from Backup
Stop the backend and frontend servers first, then run:
```powershell
.\backend\.venv\Scripts\python.exe scripts\restore.py data\backups\backup_<timestamp>
```
The restore script verifies `PRAGMA integrity_check;` on the restored database before completing.
