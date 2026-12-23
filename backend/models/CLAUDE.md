# backend/models/

## Purpose
Data types.

## Contents
- `__init__.py`: package marker.
- `database.py`: tables: `User`, `Resume`, `InterviewSession`, `QuestionAnswer`, and
  `IntegrityLog` and `InterviewReport` from the earlier version.
- `schemas.py`: request and response types. Those for audio, video, integrity and agents are from
  the earlier version.

## How it fits in
`resume_id` and `session_id` are the public identifiers. The numeric `id` is internal.
