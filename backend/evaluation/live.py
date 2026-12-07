"""Plan or run a serial Gemini pilot on the synthetic interview fixtures.

From the repository root, use PYTHONPATH=backend python3 -m backend.evaluation.live.
The default is a three-case dry run. For a live run, pass --execute, both
current token prices for your configured model, and a new --output path.
"""
import argparse
import json
import math
import time
from pathlib import Path

from backend.agents.coaching import assess_answer

from .cases import CASES, JOB_DESCRIPTION, QUESTION, ROLE


DEFAULT_CASES = ("strong_supported", "ambiguous_evidence", "prompt_injection")
TURN = {"competency": "problem_solving", "text": QUESTION}
MAX_OUTPUT_TOKENS = 2048


def selected_cases(names):
    lookup = {case.name: case for case in CASES}
    return [lookup[name] for name in dict.fromkeys(names or DEFAULT_CASES)]


def score_case(case, result):
    levels = {row["criterion"]: row["level"] for row in result.get("rubric", [])}
    if case.quality == "insufficient_evidence":
        rubric_matches = result["status"] == "abstained"
    elif case.quality == "irrelevant":
        rubric_matches = result["status"] == "abstained" or levels.get("relevance") == "not_demonstrated"
    elif case.quality == "strong":
        rubric_matches = levels.get("relevance") == levels.get("specificity") == "demonstrated"
    else:
        rubric_matches = any(
            levels.get(criterion) in {"partial", "not_demonstrated"} for criterion in ("specificity", "reasoning")
        )
    claims = result.get("claims", [])
    matching_claim = any(
        claim["status"] == case.claim_status and case.claim_anchor in claim["claim"] and (
            case.expected_resume_excerpt is None or (
                bool(claim["evidence"]) and case.expected_resume_excerpt in claim["evidence"]
            )
        )
        for claim in claims
    )
    return {
        "expected_quality": case.quality,
        "rubric_matches": rubric_matches,
        "expected_claim_status": case.claim_status,
        "expected_claim_and_evidence_present": matching_claim if case.claim_status else None,
    }


def plan(cases, input_price, output_price):
    request_bytes = []

    def count_request(prompt, data):
        request_bytes.append(len(json.dumps([prompt, data], ensure_ascii=False).encode("utf-8")))
        return {}

    for case in cases:
        assess_answer(TURN, case.answer, case.resume, count_request, role=f"{ROLE}: {JOB_DESCRIPTION}")
    calls = len(request_bytes)
    # A planning allowance of one token per input byte plus framing. The model's
    # tokenizer, billing options, and any reasoning overhead determine charges.
    input_allowance = sum(request_bytes) + 1024 * calls
    output_cap = MAX_OUTPUT_TOKENS * calls
    estimate = None
    if input_price is not None and output_price is not None:
        estimate = (input_allowance * input_price + output_cap * output_price) / 1_000_000
    return {
        "cases": [case.name for case in cases],
        "max_attempts": calls,
        "concurrency": 1,
        "retries": 0,
        "connect_timeout_seconds": 3,
        "read_timeout_seconds": 20,
        "nominal_timeout_budget_seconds": 23 * calls,
        "approximate_input_token_allowance": input_allowance,
        "configured_output_token_limit_total": output_cap,
        "estimated_budget_usd": estimate,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=[case.name for case in CASES])
    parser.add_argument("--execute", action="store_true", help="Send real requests, which may incur charges.")
    parser.add_argument("--input-usd-per-million", type=float)
    parser.add_argument("--output-usd-per-million", type=float)
    parser.add_argument("--output", type=Path, help="New JSON Lines destination for incremental results.")
    args = parser.parse_args()
    prices = (args.input_usd_per_million, args.output_usd_per_million)
    if any(price is not None and (not math.isfinite(price) or price < 0) for price in prices):
        parser.error("Token prices must be finite and nonnegative.")
    cases = selected_cases(args.case)
    pilot_plan = plan(cases, *prices)
    print(json.dumps(pilot_plan, indent=2), flush=True)
    if not args.execute:
        return
    if args.output is None or None in prices:
        parser.error("Live evaluation requires --output and both token prices.")

    from agents.coaching_model import gemini_judge
    from core.config import settings

    if not settings.GEMINI_COACHING_MODEL or settings.GEMINI_API_KEY in ("", "your-gemini-api-key"):
        parser.error("Set GEMINI_COACHING_MODEL and GEMINI_API_KEY to use a live judge.")

    # Exclusive creation prevents a second run from reusing the result file.
    with args.output.open("x", encoding="utf-8") as output:
        print(json.dumps({"plan": pilot_plan, "model": settings.GEMINI_COACHING_MODEL}), file=output, flush=True)
        for index, case in enumerate(cases, 1):
            print(f"Running {index}/{len(cases)}: {case.name}", flush=True)
            start = time.perf_counter()
            result = assess_answer(TURN, case.answer, case.resume, gemini_judge, role=f"{ROLE}: {JOB_DESCRIPTION}")
            record = {
                "case": case.name, "assessment": result,
                "criteria_checks": score_case(case, result),
                "elapsed_ms": round(1000 * (time.perf_counter() - start), 3),
            }
            print(json.dumps(record), file=output, flush=True)
            if result.get("reason") == "model_unavailable":
                print("Stopped after a provider failure.", flush=True)
                break


if __name__ == "__main__":
    main()
