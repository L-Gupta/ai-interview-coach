# Evidence-grounded interview practice

## Baseline and design

At baseline commit `df2dd8a3640f9ae2a04aafc6d70830516725a04d`, the
orchestrator recorded answer text without a citation-validated rubric.
The question generator accepted repeated output and had no explicit
competency coverage policy. The browser called routes that were absent
from the mounted API, and the legacy upload and interview agents used
different retrieval namespaces.

The active practice path uses authenticated uploads and private, database-backed
sessions. It asks one question each on experience, problem solving,
collaboration, and role knowledge, followed by a distinct question for the
least demonstrated competency. An abstention receives first priority and
ties follow question-bank order. The server validates the pending question
and records at most one answer per turn. The report retains submitted text,
any assessment, and the competency for each turn.

Gemini feedback is off by default and requires session consent. The judge
returns three rubric rows, each with an exact excerpt from the submitted
answer. A malformed or ungrounded rubric produces self-review prompts.
For résumé checks, a claim must be copied from the answer. A supported
or contradicted label requires an exact résumé excerpt. A missing or
invalid excerpt downgrades the label to insufficient evidence. An absence
label requires extraction that stayed within supported bounds. This
check treats unreadable pages and unsupported content conservatively.

Each provider attempt receives at most 6,000 answer characters and 16,000
résumé characters. Résumé parsing is local and reads up to 20 PDF pages or
a DOCX archive with at most 25 MB of expanded entries. Scanned PDFs
without selectable text are rejected. The practice path uses typed content
without scoring audio, video, emotion, or integrity.

## Offline pilot

The pilot runs nine fixed synthetic cases. It loads baseline methods from
Git and supplies controlled model responses, including a fabricated
résumé quote. The scheduling comparison feeds the baseline generator a
repeated answer for five turns and exercises the new scheduler for the
same number of turns.

| Measure | Baseline | Evidence-grounded path |
| --- | ---: | ---: |
| Assessments returned where expected | 0/6 | 6/6 |
| Expected abstentions returned | 0/3 | 3/3 |
| Expected claim labels under scripted responses | 0/5 | 5/5 |
| Citations found in their source | 0 returned | 21/21 |
| Decisive claim labels lacking the expected excerpt | 0 returned | 0/3 |
| Competencies covered | 1/4 | 4/4 |
| Exact duplicate questions in five turns | 4 | 0 |
| Paid calls | 0 | 0 |

The archived JSON preserves the original pilot results. A rerun reproduced
all counters. Elapsed times depend on the machine and baseline Git lookup.
[Offline pilot results](offline-pilot.json)

The cases measure lexical attribution, fallback behavior, and the configured
question policy. An exact quote can still be semantically irrelevant to a
judgment. Scripted outputs cannot establish semantic accuracy, fairness,
or resistance to prompt injection in a live deployment. Live Gemini
judgment quality remains unverified because no credentials and configured
model were available for submission.

## Reproduce

Run from a Git checkout containing the baseline commit. Install backend
requirements as described in the README, then run from the repository root.

```sh
PYTHONPATH=backend python -m unittest backend.evaluation.test_coaching backend.evaluation.test_coaching_api backend.file.test_resume_text
PYTHONPATH=backend python -m backend.evaluation.benchmark --output /tmp/interview-pilot.json
PYTHONPATH=backend python -m backend.evaluation.live
```

The last command prints a dry-run plan for three synthetic cases. For a
paid pilot, configure both Gemini environment variables and pass
`--execute`, `--input-usd-per-million`, `--output-usd-per-million`, and
`--output` with a new JSONL path. Results are written incrementally with
one request at a time and no automatic retries. The plan's cost estimate
uses token allowances and the supplied prices.

From `frontend/` run the browser contract tests and production build.

```sh
npm ci
CI=true npm test -- --watchAll=false --runInBand
CI=true npm run build
```

For a manual browser smoke test, open the local frontend and create a
synthetic account. Upload a PDF or DOCX with selectable text. Submit five
answers with Gemini feedback off and verify four competencies, five
distinct questions, self-review prompts, and a report that survives page
reload. With Gemini enabled for a session and the server unconfigured,
verify the unavailable-feedback state and early completion. The API
regressions additionally verify owner isolation, answer retries, and
grounded feedback with an injected judge.

The older standalone integration and agentic-file scripts target the
legacy flow and assume its routes, services, or credentials. The commands
above cover the current credential-free practice flow.
