# Roadmap: AI Interview Coach

The whole plan: scope, long-term goal, and every feature in build order. Written for the Claude
agents building the project. `PROGRESS.md` is the user's short view of where we are now.

> Drafted on 2026-12-23 from the README and the code. Features marked `paused` are suggestions the user
> has not agreed to. Change one to `todo` to approve it.

## Goal

Candidates get better at interviews through honest, specific feedback they can check against their own words. Done means the
feedback is useful, never invented, and private to the user.

## Scope

**In scope:** accounts, résumé upload, role-based practice questions, typed answers, optional Gemini feedback, and private reports.

**Out of scope:** scoring emotion, voice, video or honesty. The current version left these out.

## How agents use this file

1. Pick the first feature, top to bottom, that is `todo` and whose dependencies are all `done`.
   If one is already `in-progress`, continue that one instead.
2. Set it to `in-progress` and make it the current task in `PROGRESS.md`, with its sub-tasks.
3. When every sub-task is ticked, set it to `done`, then update Completed and Next in `PROGRESS.md`.
4. If nothing can be picked, stop and tell the user why.

| Status | Meaning |
|---|---|
| `todo` | Ready once its dependencies are done |
| `in-progress` | Being built |
| `paused` | Waiting on the user. Say what for |
| `human-only` | Agents must not touch it. Say why |
| `done` | Every sub-task finished |

Agents may change statuses and add features the user agreed to. Changing the goal, the scope or the
order is the user's call: suggest it, don't do it.

## Roadmap

Milestones in order, each one a usable step toward the goal. Features inside are in build order.

```
### Milestone 1: <what works at the end of it>
- **<Feature>** · slug: `<slug>` · status: todo · depends on: none
  - <what it does and why it's needed>
```

### Milestone 1: Evidence-grounded practice
- **Accounts, résumé upload and Docker setup** · slug: `foundation` · status: done · depends on: none
- **Practice sessions with grounded feedback and reports** · slug: `grounded-coaching` · status: done · depends on: `foundation`

### Milestone 2: Safe to host
- **Login hardening** · slug: `login-hardening` · status: paused · depends on: none
  - Require a real secret, limit attempts, and finish or remove refresh tokens. Covers T-01, T-02 and T-04.
- **Remove the earlier version** · slug: `remove-legacy` · status: paused · depends on: none
  - Delete unused agents, components and packages. Makes installs and the Docker image much smaller. Covers T-05.
- **Database migrations** · slug: `migrations` · status: paused · depends on: none
  - Set up Alembic, which is installed but not configured. Covers T-03.

## Later

Ideas that aren't part of the plan yet. Agents don't pick from here.
