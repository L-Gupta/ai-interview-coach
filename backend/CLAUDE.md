# backend/

## Purpose
FastAPI service: accounts, résumés, practice sessions and feedback.

## Contents
- `__init__.py`: package marker.
- `main.py`: creates the app and CORS, mounts the routers under `/api/v1`, and creates the tables
  on startup.
- `api/`: account and interview endpoints.
- `agents/`: question choice and feedback, plus unused agents from the earlier version.
- `file/`: résumé endpoints and text extraction, plus an unused pipeline from the earlier version.
- `auth/`: passwords, tokens and the signed-in user.
- `core/`: settings.
- `database/`: engine and sessions.
- `models/`: tables, and request and response types.
- `evaluation/`: tests, sample cases and benchmarks for the feedback.
- `requirements.txt`: dependencies. Many are only for the unused code.
- `Dockerfile`: image with TensorFlow and system libraries, also for the unused code.
- `.dockerignore`: files left out of the image.
- `test_integration.py`: older manual script, needs a running server.
- `test_file_functionality.py`: older manual script for the unused file pipeline.
- `verify_setup.py`: older manual check that packages import.

## How it fits in
Flow of an answer: `api/v1/interview.py` checks the session, `file/resume_text.py` reads the
résumé, `agents/coaching.py` rates the answer, and the database saves both together.

## Gotchas
- Imports are `core.*` and `api.*`, so run from this folder or set `PYTHONPATH=backend`.
- The `test_*.py` files here are scripts, not automated tests. Those are in `evaluation/` and
  `file/test_resume_text.py`.
