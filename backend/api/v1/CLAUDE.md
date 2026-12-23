# backend/api/v1/

## Purpose
Endpoints under `/api/v1`.

## Contents
- `__init__.py`: package marker.
- `auth.py`: register, login and `/auth/me`.
- `interview.py`: start a session, get the question, answer it, and read the status or report.
  Ending early is allowed.

## How it fits in
Called by `frontend/src/api.js`. Uses `agents/coaching.py` for questions and ratings.

## Gotchas
- The browser sends the question text back with each answer. If it isn't the pending question, the
  reply is 409.
- Sending the same answer twice returns the saved result. A different answer to an answered
  question is refused.
- Ratings are kept in `InterviewSession.agent_memory`, answers in `QuestionAnswer`. The report
  joins them.
