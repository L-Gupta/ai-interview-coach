# scripts/

## Purpose
Developer scripts, run from the project root.

## Contents
- `verify.sh`: Tests and builds the frontend, then runs the backend tests. Stops at the first
  failure.

## How it fits in
CI (`.github/workflows/ci.yml`) runs `verify.sh`, so a local pass and a CI pass mean the same
thing.

## Gotchas
- On Windows one backend test fails: `test_uploads_get_unique_ids_and_are_private` checks Linux
  file permissions. CI runs on Linux.
