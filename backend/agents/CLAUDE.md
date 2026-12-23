# backend/agents/

## Purpose
Question choice and feedback. Only two modules are in use.

## Contents
- `__init__.py`: package marker.
- `coaching.py`: in use. The question bank, `next_question`, and `assess_answer`, which checks
  every quote and gives up rather than guess.
- `coaching_model.py`: in use. `gemini_judge`, one Gemini request with a fixed response format and
  no retries.
- `orchestrator.py`: unused. LangGraph workflow of the earlier version.
- `interviewer_agent.py`: unused. Generated questions from the résumé.
- `audio_analysis_agent.py`: unused. Tone of voice.
- `video_analysis_agent.py`: unused. Facial expressions.
- `integrity_agent.py`: unused. Cheating detection from video.
- `base.py`: unused. Shared memory and tool types for the agents above.

## How it fits in
`api/v1/interview.py` imports only the two coaching modules.

## Gotchas
- `assess_answer` is given the model as a function, so tests can pass a fake one.
- Model errors never reach the user. They get self-review prompts instead.
