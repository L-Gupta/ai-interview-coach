# Decisions

Important choices about how this project is built, and why. Append-only: never rewrite an old entry: add a new one
that supersedes it.

```
## ADR-001: <the decision in a few words>
Date: YYYY-MM-DD
Status: Proposed | Accepted | Superseded by ADR-NNN
Context: what forced a choice
Decision: what we chose
Alternatives considered: what lost, and why
Consequences: what this makes easier and harder
```

---

The entries below were reconstructed on 2026-12-23 from the code, comments and git history. "Not recorded"
means the reason was never written down.

## ADR-001: Every rating must quote the answer
Date: 2026-12-06
Status: Accepted
Context: The earlier version had no feedback rubric whose sources could be checked
Decision: Accept a rating only if its quote is found word for word. Otherwise show self-review prompts
Alternatives considered: Free-form model feedback
Consequences: Nothing is invented, but a quote can still be a poor reason for a rating

## ADR-002: Questions come from a fixed bank
Date: 2026-12-06
Status: Accepted
Context: Generated questions could repeat, and nothing ensured all skills were covered
Decision: Ask one question on each of four skills, then follow up on the weakest
Alternatives considered: The LangGraph interviewer agent, still in the code but unused
Consequences: Predictable and free to run. Less tailored to the résumé

## ADR-003: Model feedback is off by default
Date: 2026-12-06
Status: Accepted
Context: Answers and résumés are personal
Decision: Require server configuration and the user's consent for each session
Alternatives considered: Not recorded
Consequences: The app works without a key. Most users see self-review prompts first

## ADR-004: Practice uses text only
Date: 2026-12-06
Status: Accepted
Context: Not recorded
Decision: Leave audio, video, emotion and integrity analysis out of the active workflow
Alternatives considered: The earlier audio and video agents
Consequences: Simpler and more private. The old code and its packages remain

## ADR-005: The database is the only session state
Date: 2026-12-06
Status: Accepted
Context: Sessions must be private, and each question answered once
Decision: Store the session in the database, and save an answer only if the session hasn't moved on
Alternatives considered: Not recorded
Consequences: Safe against restarts, double clicks and two open tabs
