# Git & GitHub Setup Guide (Windows PowerShell)

Git was not detected in `PATH` on this machine during inspection. Follow these beginner-friendly steps when you are ready to publish your project to GitHub.

> **Never commit `.env` files, passwords, API keys, uploaded user photos, or `.pt` model weights.** All of these are already listed in `.gitignore`.

---

## Step 1: Install Git for Windows

Download from https://git-scm.com/download/win (keep default settings), **OR** run in PowerShell:

```powershell
winget install --id Git.Git -e
```

Close and reopen PowerShell, then verify:

```powershell
git --version
```

Configure your identity (one-time):

```powershell
git config --global user.name "Your Full Name"
git config --global user.email "you@example.com"
```

---

## Step 2: Initialize the Repository & Double-Check Ignored Files

```powershell
cd C:\Users\kisho\OneDrive\Desktop\roadcare
git init
git status
```

**Verify these paths do NOT appear under "Untracked files":**
- `backend/.env`
- `frontend/.env`
- `backend/.venv/`
- `frontend/node_modules/`
- `frontend/dist/`
- `backend/uploads/*` (only `.gitkeep` should be tracked)
- `backend/models_weights/*.pt`

Double-check explicitly:

```powershell
git check-ignore -v backend\.env frontend\.env backend\.venv frontend\node_modules
```

---

## Step 3: Make Your First Local Commit

```powershell
git add .
git status   # Inspect every staged file carefully before committing!
git commit -m "Initial commit: RoadCare AI full-stack platform (Phases 1-13)"
```

---

## Step 4: Push to GitHub (Only When Ready)

1. Go to https://github.com/new and create a **new repository** named `roadcare-ai` (do **not** add README/.gitignore on GitHub since they already exist locally).
2. Copy the HTTPS repository URL and run:

```powershell
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/roadcare-ai.git
git push -u origin main
```

---

## Troubleshooting

- **Accidentally staged `.env`?** Unstage it immediately before committing:
  ```powershell
  git reset HEAD backend\.env frontend\.env
  ```
- **Need to run npm scripts in PowerShell?** Use `npm.cmd` if `npm.ps1` is blocked by execution policy.
- **Need to run Python in backend?** Use `.\.venv\Scripts\python.exe`.
