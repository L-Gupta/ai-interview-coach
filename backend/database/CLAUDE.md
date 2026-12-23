# backend/database/

## Purpose
Database connection.

## Contents
- `__init__.py`: package marker.
- `session.py`: engine, `get_db` and `init_db`. Query values are kept out of error messages.

## How it fits in
SQLite by default, PostgreSQL in Docker.

## Gotchas
- There are no migrations. `init_db` adds missing tables but never changes existing ones.
