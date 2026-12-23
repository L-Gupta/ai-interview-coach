# backend/core/

## Purpose
Configuration.

## Contents
- `__init__.py`: package marker.
- `config.py`: `settings`, read from the environment.

## Gotchas
- `SECRET_KEY` has an unsafe default. See `THREATS.md`.
- Feedback needs both `GEMINI_COACHING_MODEL` and `GEMINI_API_KEY`. The Pinecone, Deepgram,
  LangChain and Redis settings are for unused code.
