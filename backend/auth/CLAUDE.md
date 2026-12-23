# backend/auth/

## Purpose
Passwords, tokens and access checks.

## Contents
- `__init__.py`: package marker.
- `utils.py`: password hashing, and creating and reading login tokens.
- `dependencies.py`: `get_current_active_user`, required by every private endpoint.

## How it fits in
Uses the secret and lifetimes in `backend/core/config.py`.

## Gotchas
- Refresh tokens are created, but no endpoint accepts them.
