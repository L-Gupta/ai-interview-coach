# Threats

Anything that harms production or could: security holes, bugs, rough edges. How to handle each
level is in `.claude/rules/threats.md`.

IDs count up (T-01, T-02, ...) and are never reused. Once fixed, an entry shrinks to its ID and
title and moves to the bottom. Never write a secret's value or exploit steps here.

```
### T-01: <short title>
- **Found:** YYYY-MM-DD, on <branch>
- **Location:** <files or service>
- **Problem:** <what's wrong and what it could cause>
- **Fix:** <what needs to change>
```

## High

### T-01: The app starts with a known login secret
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/core/config.py`, `.env.example`
- **Problem:** If `SECRET_KEY` isn't set, a default from the source code is used, and `.env.example` doesn't list it. Logins on such a server can't be trusted
- **Fix:** Refuse to start without a strong secret outside development, and add it to `.env.example`

## Medium

### T-02: Login has no attempt limit
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/api/v1/auth.py`
- **Problem:** Passwords can be guessed without slowing down
- **Fix:** Limit attempts per account and address

### T-03: Database changes have no migrations
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/database/session.py`, `backend/requirements.txt`
- **Problem:** Tables are created at startup, but existing ones are never changed. A new column breaks a running installation
- **Fix:** Configure Alembic and add a first migration

## Low

### T-04: Refresh tokens can't be used
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/api/v1/auth.py`, `frontend/src/api.js`
- **Problem:** Login returns a refresh token, but no endpoint accepts it, so users are signed out after 30 minutes
- **Fix:** Add the endpoint, or stop issuing the token

### T-05: Unused code from the earlier version
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/agents/`, `backend/file/`, `frontend/src/components/interview/`, `backend/requirements.txt`
- **Problem:** It confuses readers, and pulls in TensorFlow, OpenCV and other large packages
- **Fix:** Delete it once you are sure it won't return

### T-06: Uploaded résumés are never deleted
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/file/agentic_file_router.py`
- **Problem:** Personal files stay on the server for good, with no way for a user to remove them
- **Fix:** Add deletion and a retention period

### T-07: One test fails on Windows
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/file/test_resume_text.py`
- **Problem:** A check for Linux file permissions fails, so `verify.sh` can't pass on Windows
- **Fix:** Skip that check on Windows

## Fixed

One line each: `- T-01: <short title>`
