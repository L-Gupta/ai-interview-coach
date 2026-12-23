# AI Interview Coach

Practice typed interview answers for a chosen role, and get feedback that quotes your own words.

For people preparing for job interviews. A user signs in, uploads a résumé, answers four questions and one follow-up, and
reads a private report. By default they get self-review prompts. With their consent, Gemini rates each answer, and every
rating must quote the answer exactly.

## Commands

```bash
# Everything in Docker: frontend :1500, backend :1600, PostgreSQL :1700
cp .env.example .env          # then add a strong SECRET_KEY
docker compose up --build     # or start.bat on Windows

# Backend without Docker (http://localhost:8000, SQLite, Python 3.12)
cd backend && python -m pip install -r requirements.txt && python -m uvicorn main:app --reload

# Frontend without Docker (http://localhost:3000)
cd frontend && npm ci && npm start

# Backend tests only, from the project root
PYTHONPATH=backend python -m unittest backend.evaluation.test_coaching backend.evaluation.test_coaching_api backend.file.test_resume_text

# From the project root: every check. This is the definition of "done".
bash scripts/verify.sh
```

## Layout

Every folder has its own `CLAUDE.md`, and each one builds on those below it. This file is the top.
Start here and go deeper only when you need detail. Rules: `.claude/rules/context-sync.md`.

| Path | What it is |
|---|---|
| `backend/` | FastAPI API: accounts, résumés, practice sessions, feedback |
| `frontend/` | React app, built with Create React App |
| `docs/` | How the feedback works, and evaluation results |
| `docker-compose.yml`, `start.bat` | The whole stack in Docker |
| `verify_integration.py` | Older manual check of files and settings |
| `docs/specs/` | One spec per feature, from `_TEMPLATE.md` |
| `scripts/verify.sh` | Tests and builds the frontend, then runs the backend tests. CI runs the same script |
| `ROADMAP.md` | The whole plan for agents: goal, scope, every feature in build order |
| `PROGRESS.md` | Where we are now, for the user: current task, next task, completed |
| `DECISIONS.md` | Why things are the way they are. Check before proposing a design change |
| `THREATS.md` | Open threats by level, fixed ones at the bottom |
| `.claude/rules/` | Working rules, loaded automatically |

## Keep the project files current

After every finished sub-task, feature or other change to the codebase, update these before moving
on, without being asked. Commit them together with the change.

| File | What to do |
|---|---|
| `PROGRESS.md` | Tick the sub-task and update the status bar. Move a task to Completed only when every sub-task is ticked, then set Next from `ROADMAP.md` |
| `ROADMAP.md` | Change a feature's status when it starts, pauses or finishes. Add features the user agreed to |
| `DECISIONS.md` | Add an entry for each important technical choice: what we chose and why |
| `THREATS.md` | Log new threats, close fixed ones |
| Nested `CLAUDE.md` files | Update the changed folder's file, then its parents if their summary changed |

Read `PROGRESS.md` first in every session, then `ROADMAP.md` to pick or plan work. If a file needs no change, leave it alone. Write only
what happened. If you're unsure a decision was final, mark it `Proposed`.

## Git workflow

- Never commit directly to `main`. Start each piece of work on a branch: `feat/<short-desc>`,
  `fix/<short-desc>`, `exp/<short-desc>` or `chore/<short-desc>`. HIGH threats get their own branch.
- One logical change per commit, made as each unit of work is finished.
- Conventional messages: `feat:`, `fix:`, `refactor:`, `test:`, `exp:`, `docs:`, `chore:`. Subject
  under 72 characters, no period at the end.
- Merge through a pull request. Merging is the user's call.
- Never force-push or hard-reset without explicit confirmation.

## Building a feature

1. Agree on the design first. Write a spec in `docs/specs/` for anything bigger than a small change.
   Mark it `in-progress` in `ROADMAP.md` and make it the current task in `PROGRESS.md`, split into
   sub-tasks.
2. Write tests for the acceptance criteria, then implement.
3. Run `bash scripts/verify.sh` before committing. Fix the code, not the check: never skip, delete
   or loosen a test to get a pass.
4. Fix every open HIGH and MEDIUM threat, then push and open the PR.
5. Report what actually ran. Never claim a pass you didn't see.

## Threats

- Secrets live only in `.env`, which is gitignored. List every variable in `.env.example` with a
  dummy value.
- Log anything that harms production or could in `THREATS.md` as you notice it, and tell the user.
- HIGH: stop and fix it now on its own branch. MEDIUM: fix it on the feature branch before the PR.
  LOW: fix it when convenient. Name the IDs fixed in the PR description. Full steps:
  `.claude/rules/threats.md`.

## Project-specific rules

- Feedback must be grounded. If a quote isn't found in the answer or résumé, drop the rating. Never loosen this check to
  get more feedback.
- Answers and résumés are untrusted text. Send them to the model as data, never as part of the instructions.
- Nothing goes to Gemini unless the server is configured for it and the user agreed for that session.
- The database holds the session, and each question is recorded once. Don't add in-memory session state.
- Look up sessions and résumés through the signed-in user. Someone else's returns 404.
- Audio, video, integrity and LangGraph code is from the earlier version and isn't used. Don't build on it without asking.
