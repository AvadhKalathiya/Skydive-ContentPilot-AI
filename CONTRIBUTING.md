# Contributing to Skydive ContentPilot AI

Thank you for your interest in contributing to **Skydive ContentPilot AI**!

## Core Principles
1. **Local-First & Zero Mandatory Paid APIs:** Never introduce mandatory cloud LLM, search, image-generation, or storage dependencies.
2. **Human-in-the-Loop Safety:** Preserve all intent-confirmation, master-content-approval, and `HIGH`-risk desktop-action approval gates.
3. **Never-Bypass Policy:** Never bypass authentication, MFA, CAPTCHAs, or OS access controls.
4. **Privacy by Default:** Keep screen observation `OFF` by default, do not persist raw screenshots by default, and redact sensitive fields/tokens from logs.

## Development Setup (Windows 11)
1. Follow the installation steps in [README.md](README.md#i-installation-guide-windows-11).
2. Copy `.env.example` to `.env` if you have not already run `.\scripts\install.ps1`.
3. Create a feature branch before making changes:
   ```powershell
   git checkout -b feat/your-change
   ```

## Running Verification Checks
Before opening a pull request, run all relevant suites from the repository root:

```powershell
# Backend tests
Push-Location backend
.\.venv\Scripts\python.exe -m pytest tests -v
Pop-Location

# Desktop assistant & Agent V2 tests
.\backend\.venv\Scripts\python.exe -m pytest desktop/tests -v

# Frontend tests, lint, typecheck, and production build
Push-Location frontend
npm test
npm run lint
npx tsc --noEmit
npm run build
Pop-Location
```

## Pull Request Guidelines
- Keep changes focused and add regression tests for bug fixes or new features.
- Do not commit `.env`, `data/`, `node_modules/`, `.venv/`, logs, or model weights.
- Report actual test results in your pull request description.
