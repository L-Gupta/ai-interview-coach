"""Single-attempt Gemini adapter for the coaching rubric."""

import json

import requests

from core.config import settings


def _rows(fields: dict) -> dict:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {field: {"type": "string", **options} for field, options in fields.items()},
            "required": list(fields),
        },
    }


RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "rubric": _rows({
            "criterion": {"enum": ["relevance", "specificity", "reasoning"]},
            "level": {"enum": ["demonstrated", "partial", "not_demonstrated"]},
            "evidence": {},
        }),
        "claims": _rows({
            "claim": {},
            "status": {"enum": ["supported", "contradicted", "not_mentioned", "insufficient"]},
            "evidence": {},
        }),
    },
    "required": ["rubric", "claims"],
}


def gemini_judge(system_prompt: str, data: dict) -> dict:
    """Send bounded data to the configured model without tools or automatic retries."""
    model = settings.GEMINI_COACHING_MODEL
    if not model or settings.GEMINI_API_KEY in ("", "your-gemini-api-key"):
        raise RuntimeError("Coaching model is not configured")
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": settings.GEMINI_API_KEY},
        json={
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(data, ensure_ascii=False)}]}],
            "generationConfig": {
                "temperature": 0,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
                "responseJsonSchema": RESPONSE_SCHEMA,
            },
        },
        timeout=(3, 20),
        allow_redirects=False,
    )
    response.raise_for_status()
    candidate = response.json()["candidates"][0]
    if candidate.get("finishReason") != "STOP":
        raise ValueError("Incomplete coaching response")
    return json.loads("".join(
        part.get("text", "") for part in candidate["content"]["parts"] if not part.get("thought")
    ))
