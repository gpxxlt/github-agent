"""Entry point for the eval harness. Parses CLI args and orchestrates grading."""

import argparse
import json
import os
from datetime import datetime, timezone

from agent import run as agent_run
from eval.cases import single
from eval.run_check import run_check
from eval.run_judge import run_judge
from eval.run_analytics import run_analytics
from eval.schema import Case

EVAL_RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eval_results")


def _load_cases(suites: list[str]) -> list[Case]:
    """Load cases for the requested suites. Multi and negative are not yet implemented."""
    cases: list[Case] = []
    if "single" in suites:
        cases.extend(single.CASES)
    return cases


def run_agent(suites: list[str], k: int) -> list[dict]:
    """Run the agent on up to k cases per suite and return result records."""
    results = []
    for case in _load_cases(suites)[:k]:
        print(f"\n[{case.id}] Running...")
        try:
            trace = agent_run(case.owner, case.repo, case.question)
        except Exception as exc:
            trace = {
                "terminated_reason": "error",
                "final_answer": str(exc),
                "total_cost_usd": 0,
                "duration_seconds": 0,
                "steps": [],
            }
            print(f"  ERROR: {exc}")
        results.append({"case": case, "trace": trace, "check_result": None, "judge_result": None})
    return results


def _run_checks(results: list[dict]) -> None:
    for r in results:
        r["check_result"] = run_check(r["trace"], r["case"])
        cr = r["check_result"]
        status = "PASS" if cr["passed"] else "FAIL"
        print(f"  {status}  |  hit rate: {cr['hit_rate']:.0%}  keywords: {cr['hit'] or 'none'}")
        if cr["missing"]:
            print(f"  missing keywords: {cr['missing']}")
        if cr["missing_tools"]:
            print(f"  missing tools:    {cr['missing_tools']}")


def _run_judge(results: list[dict]) -> None:
    for r in results:
        r["judge_result"] = run_judge(r["trace"], r["case"])


def _save_results(results: list[dict], timestamp: datetime) -> None:
    os.makedirs(EVAL_RESULTS_DIR, exist_ok=True)
    slug = timestamp.strftime("%Y%m%dT%H%M%S")
    cases_output = [
        {
            "id":           r["case"].id,
            "owner":        r["case"].owner,
            "repo":         r["case"].repo,
            "question":     r["case"].question,
            "dimension":    r["case"].dimension,
            "check_result": r["check_result"],
            "judge_result": r["judge_result"],
        }
        for r in results
    ]
    path = os.path.join(EVAL_RESULTS_DIR, f"eval_{slug}.json")
    with open(path, "w") as f:
        json.dump({"timestamp": timestamp.isoformat(), "cases": cases_output}, f, indent=2)
    print(f"\nResults written to {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="GitHub agent eval harness")
    parser.add_argument("--k", type=int, default=3, help="max cases to run per suite (default 3)")
    parser.add_argument(
        "--suite", nargs="+", choices=["single", "multi", "negative"],
        help="which suite(s) to run; default: single",
    )
    parser.add_argument("--code-grade", action="store_true", help="run rule-based checks")
    parser.add_argument("--model-grade", action="store_true", help="run LLM-as-judge")
    args = parser.parse_args()

    if not args.code_grade and not args.model_grade:
        args.code_grade = args.model_grade = True

    suites    = args.suite or ["single"]
    timestamp = datetime.now(timezone.utc)

    results = run_agent(suites, args.k)

    if args.code_grade:
        _run_checks(results)
    if args.model_grade:
        _run_judge(results)

    check_results = [r["check_result"] for r in results if r["check_result"] is not None] or None
    judge_results = [r["judge_result"] for r in results if r["judge_result"] is not None] or None
    run_analytics(check_results, judge_results)

    _save_results(results, timestamp)


if __name__ == "__main__":
    main()
