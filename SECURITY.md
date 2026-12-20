# Security Policy

## Supported Scope
Skydive ContentPilot AI is designed as a **local-first** Windows 11 desktop application and multi-agent content studio.

## Built-In Safety Controls
- **Screen Observation Disabled by Default:** `ScreenObservationService` requires explicit user authorization (`Screen: ON`) before inspecting windows or capturing on-demand screenshots, and does not persist screenshots to disk by default.
- **Sensitive Field & Log Redaction:** Passwords, OTPs, PINs, CVVs, and token-like patterns are redacted from screen observations and rotating logs (`data/logs/desktop_assistant.log`, 1 MB × 3 backups).
- **Single-Use Fingerprinted Action Approvals:** `ActionPermissionService` classifies desktop actions into `LOW`, `MEDIUM`, `HIGH`, and `BLOCKED`. `HIGH`-risk actions require explicit per-action confirmation bound to an expiring, single-use SHA-256 fingerprint. `BLOCKED` actions (such as arbitrary shell execution or CAPTCHA/MFA/auth bypass) are unconditionally rejected.
- **Workspace Sandboxing:** `WorkspaceManager` enforces `WORKSPACE_ROOT` / `TEMP_ROOT` containment and rejects path traversal (`CWE-22`).
- **Prompt Injection Defense:** `A03` (`sanitize_untrusted_text`) strips HTML and neutralizes common prompt-injection phrases from external RSS/Atom feeds.

## Reporting a Vulnerability
If you discover a security vulnerability, **do not** open a public issue with exploit details or sensitive logs. Instead, report it privately to the repository maintainer with:
1. A clear description of the issue and affected component/file.
2. Steps to reproduce without exposing personal data or credentials.
3. Suggested remediation, if known.
