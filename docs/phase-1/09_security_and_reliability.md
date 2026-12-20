# Phase 1 — Security & Reliability Plan

**Scope:** Local-first single-user V1 desktop/web application (`127.0.0.1`).

---

## 1. Security Controls

### 1.1 API & Network Security
- **Localhost Binding:** FastAPI binds to `127.0.0.1:8000` and Next.js to `127.0.0.1:3000`.
- **Restricted CORS:** Allow only configured `FRONTEND_ORIGIN` (`http://localhost:3000`, `http://127.0.0.1:3000`).
- **Safe Error Responses:** Return structured error codes (`ASSET_VALIDATION_FAILED`, etc.) without stack traces, OS paths, or secrets.

### 1.2 Local Filesystem & Path Traversal Prevention
- **Workspace Sandboxing:** All reads, writes, imports, and deletions must resolve through `WorkspaceManager.resolve_safe_path(...)`, verifying `resolved_path.is_relative_to(WORKSPACE_ROOT.resolve())`.
- **No User/LLM-Supplied Paths:** Directory names use UUIDs/generated IDs (`project_<id>/tasks/task_<id>`). `original_filename` is stored only as metadata; disk files use sanitized generated names.
- **Symlink Escape Prevention:** Reject symlinks pointing outside `WORKSPACE_ROOT`.

### 1.3 File Upload & Asset Validation
- **Size & Format Limits:** Enforce `MAX_UPLOAD_MB` (20 MB) and allowlist (`PNG`, `JPEG`, `WebP` for images; `webm`/`ogg`/`wav` for audio).
- **Content-Based Verification:** Never trust file extensions or browser `Content-Type`. Verify image headers and decodeability using Pillow (`Image.verify()` + reopen), enforce pixel-dimension bounds (prevent decompression bombs), and compute `SHA-256` hashes.
- **No Execution:** Uploaded files are never executed or rendered as active scripts.

### 1.4 Prompt Injection & Untrusted Model/Web Outputs
- **Untrusted Web Content:** Retrieved HTML/RSS text is stripped of scripts, delimited in LLM prompts, and never allowed to override system instructions or trigger tools.
- **Untrusted LLM Output:** Ollama outputs are parsed strictly via Pydantic schemas. LLMs have **zero** access to shell execution, raw SQL, or arbitrary filesystem paths.
- **HTML/CSS Renderer Safety:** `A07` populates curated local templates with HTML-escaped text fields rather than executing arbitrary LLM-generated JavaScript.

### 1.5 Secrets & Browser Session Security
- **Environment Variables:** Store configuration in `.env` (excluded by `.gitignore`); commit only `.env.example` with placeholders.
- **Isolated Browser Context:** Playwright uses `./data/browser_profiles/private_local_profile` (excluded from Git). Never read the user's personal Chrome profile or log cookies/tokens.

---

## 2. Reliability, Recovery & Data Integrity

### 2.1 Database & File Consistency
- **Short Transactions:** Keep SQLite transactions brief; never hold locks during Ollama or Playwright execution. Enable `WAL` mode and `PRAGMA foreign_keys=ON`.
- **Atomic Asset Import:** Write upload to `99_Temp/` → validate with Pillow → atomic rename to `03_Designs/...` → commit `assets` row. Roll back / clean up temp files on failure.

### 2.2 Workflow Recovery & Logging
- **LangGraph Checkpoints:** Persist state after each completed stage so backend restarts resume from the last safe checkpoint without re-running completed LLM calls or re-opening external tabs.
- **Bounded Retries:** Max 2 retries for transient LLM JSON/network errors; 0 automatic retries for external user-assisted tabs.
- **Structured Logging:** Log `task_id`, `agent_id`, `event_type`, `status`, and safe error summaries to `workflow_events` and `./data/logs/`. Never log cookies, credentials, or raw file binaries.

### 2.3 Backup & Restore
- Back up `contentpilot.db` via SQLite `.backup()` API + `data/workspaces/` together in `./data/backups/` with a manifest. Restore both together and verify file-to-DB integrity.

---

## 3. Operations Requiring Explicit User Approval

1. **Intent Confirmation:** Before `A03` Trend Research begins.
2. **Master Content & Prompt Approval:** Before `A06` opens external tabs or `A07` finalizes design.
3. **External Website Actions:** User manually edits/downloads in Canva and submits/downloads in ChatGPT.
4. **Asset Replacement / Duplicate Handling:** Confirm before replacing an existing imported asset.
5. **Project / Task Deletion:** Explicit confirmation before deleting workspace files and DB records.
6. **Optional Paid Services (Future):** Explicit opt-in required; never enabled silently.
