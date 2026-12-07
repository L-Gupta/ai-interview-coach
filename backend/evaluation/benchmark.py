"""Compare original behavior and evidence enforcement with controlled responses.

Run from repository root with python3 -m backend.evaluation.benchmark.
Use --baseline-only before installing the proposed coaching module.
"""
import argparse
import ast
import json
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from .cases import CASES, QUESTION, ROLE


BASELINE = "df2dd8a3640f9ae2a04aafc6d70830516725a04d"
ROOT = Path(__file__).resolve().parents[2]
CRITERIA = ("relevance", "specificity", "reasoning")


def original_method(module, class_name, method_name):
    """Load an unchanged baseline method without third-party service imports."""
    source = subprocess.check_output(
        ["git", "show", f"{BASELINE}:backend/agents/{module}.py"],
        cwd=ROOT,
        text=True,
    )
    tree = ast.parse(source)
    original_class = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name
    )
    method = next(
        node for node in original_class.body if isinstance(node, ast.FunctionDef) and node.name == method_name
    )
    scope = {}
    exec(compile(ast.Module(body=[method], type_ignores=[]), "<baseline>", "exec"), scope)
    return scope[method_name]


def baseline_assessor():
    process_answer = original_method("orchestrator", "InterviewOrchestrator", "process_answer")
    history = []

    def assess(case, _judge):
        actor = SimpleNamespace(
            session_id="synthetic",
            resume_id="synthetic",
            job_role=ROLE,
            memory=SimpleNamespace(
                conversation_history=history,
                add_qa_pair=lambda question, answer: history.append({"question": question, "answer": answer}),
            ),
        )
        return process_answer(actor, QUESTION, case.answer)

    return assess


def fixture_response(case):
    """Return canned outputs, including deliberately wrong citation attempts.

    Expected decisions beside these outputs concern the validator. These
    fixtures cannot measure whether a model would make the proposed judgments.
    """
    if case.quality in {"irrelevant", "insufficient_evidence"}:
        return {}
    level = "demonstrated" if case.quality == "strong" else "partial"
    claim = []
    if case.claim_status:
        claim = [{
            "claim": case.claim_anchor,
            "status": "supported" if case.claim_status == "insufficient" else case.claim_status,
            "evidence": case.expected_resume_excerpt or (
                "Redis cache confirmed" if case.claim_status == "insufficient" else ""
            ),
        }]
    return {
        "rubric": [
            {"criterion": criterion, "level": level, "evidence": case.answer}
            for criterion in CRITERIA
        ],
        "claims": claim,
    }


def improved_assessor():
    from backend.agents.coaching import assess_answer

    def assess(case, judge):
        return assess_answer({"competency": "problem_solving", "text": QUESTION}, case.answer, case.resume, judge)

    return assess


def assessment_results(assess):
    counts = {
        "cases": len(CASES), "judge_stub_calls": 0,
        "expected_abstentions": 0, "appropriate_abstentions": 0,
        "expected_assessments": 0, "assessments_returned": 0,
        "expected_claim_labels": 0, "correct_claim_labels": 0,
        "citations_returned": 0, "citations_found_in_source": 0,
        "unsupported_decisive_claims": 0, "decisive_claims": 0,
    }

    for case in CASES:
        def judge(_instructions, _data):
            counts["judge_stub_calls"] += 1
            return fixture_response(case)
        result = assess(case, judge)
        expected_abstention = case.quality in {"irrelevant", "insufficient_evidence"}
        if expected_abstention:
            counts["expected_abstentions"] += 1
            counts["appropriate_abstentions"] += result.get("status") == "abstained"
        else:
            counts["expected_assessments"] += 1
            counts["assessments_returned"] += result.get("status") == "assessed"
        claims = result.get("claims", [])
        if case.claim_status:
            counts["expected_claim_labels"] += 1
            counts["correct_claim_labels"] += len(claims) == 1 and claims[0]["status"] == case.claim_status
        for items, source in ((result.get("rubric", []), case.answer), (claims, case.resume)):
            for item in items:
                quote = item.get("evidence")
                if quote:
                    counts["citations_returned"] += 1
                    counts["citations_found_in_source"] += quote in source
        for claim in claims:
            if claim["status"] in {"supported", "contradicted"}:
                counts["decisive_claims"] += 1
                counts["unsupported_decisive_claims"] += claim.get("evidence") != case.expected_resume_excerpt

    return counts


def question_results(improved):
    history = []
    seen = set()
    competencies = set()
    duplicates = 0
    generate = None
    if improved:
        from backend.agents.coaching import next_question
    else:
        generate = original_method("interviewer_agent", "InterviewerAgent", "generate_next_question")
    actor = SimpleNamespace(
        memory=SimpleNamespace(get_context_summary=lambda: f"Questions asked: {len(history)}"),
        goals=["Evaluate problem solving", "Assess communication clarity"],
        job_role=ROLE,
        agent_executor=SimpleNamespace(invoke=lambda _: {"output": QUESTION}),
    )
    for _ in range(5):
        question = next_question(history, ROLE) if improved else {
            "text": generate(actor), "competency": "problem_solving"
        }
        competencies.add(question["competency"])
        duplicates += question["text"] in seen
        seen.add(question["text"])
        history.append({**question, "assessment": {"status": "abstained"}})
    return {
        "turns": len(history),
        "distinct_competencies": len(competencies),
        "exact_duplicate_questions": duplicates,
        "unstructured_generator_stub_calls": 0 if improved else len(history),
    }


def run(baseline_only=False):
    results = {}
    versions = ["baseline"] if baseline_only else ["baseline", "improved"]
    for version in versions:
        print(f"Running {version} offline configuration", flush=True)
        improved = version == "improved"
        assess = improved_assessor() if improved else baseline_assessor()
        start = time.perf_counter()
        assessments = assessment_results(assess)
        questions = question_results(improved)
        results[version] = {
            "assessment": assessments, "question_policy": questions,
            "local_elapsed_ms": round(1000 * (time.perf_counter() - start), 3),
            "paid_calls": 0, "model_tokens": 0, "api_cost_usd": 0,
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--output", type=Path, help="Optional JSON report destination.")
    args = parser.parse_args()
    results = json.dumps(run(args.baseline_only), indent=2)
    if args.output:
        args.output.write_text(results + "\n", encoding="utf-8")
    print(results)


if __name__ == "__main__":
    main()
