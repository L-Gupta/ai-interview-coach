# backend/evaluation/

## Purpose
Tests and measurements for the feedback, using invented people only.

## Contents
- `__init__.py`: package description.
- `cases.py`: nine sample answers with the expected result.
- `test_coaching.py`: rules for ratings, quotes and question order.
- `test_coaching_api.py`: the full flow through the API, with a fake model.
- `benchmark.py`: compares the earlier version with the current one, without network access.
- `live.py`: plans or runs a small test with the real Gemini model.

## How it fits in
Results are described in `docs/evidence-grounded-coaching.md`.

## Gotchas
- `benchmark.py` reads an old commit from git history, so it fails in a shallow clone.
- `live.py` can make paid requests.
