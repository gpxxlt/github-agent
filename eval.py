"""Eval harness — runs a fixed question set and reports pass/fail."""

import json
import os
import sys
import time
from datetime import datetime, timezone

from agent import run

OWNER = "anthropics"
REPO = "claude-cookbooks"

EVAL_CASES = [
    {
        "id": "momentum",
        "question": "Is anthropics/claude-cookbooks gaining or losing momentum over the last 6 months?",
        "must_contain": ["commit", "star", "contributor", "momentum"],
    },
    {
        "id": "top_contributors",
        "question": "Who are the top contributors to anthropics/claude-cookbooks and what areas do they work in?",
        "must_contain": ["contributor", "commit"],
    },
    {
        "id": "maintainer_burnout",
        "question": "Are there signs of maintainer burnout in anthropics/claude-cookbooks?",
        "must_contain": ["issue", "commit", "contributor"],
    },
    {
        "id": "recent_direction",
        "question": "What is the recent direction of development in anthropics/claude-cookbooks based on merged PRs?",
        "must_contain": ["pr", "pull request", "merge"],
    },
    {
        "id": "contribution_trend",
        "question": "Is there a recent trend of more or fewer contributions into anthropics/claude-cookbooks?",
        "must_contain": ["commit", "contributor", "trend"],
    },
]


def check(trace: dict, must_contain: list[str]) -> tuple[bool, list[str], list[str], float]:
    answer          = (trace.get("final_answer") or "").lower()
    missing         = [kw for kw in must_contain if kw not in answer]
    hit             = [kw for kw in must_contain if kw in answer]
    hit_rate        = len(hit) / len(must_contain) if must_contain else 0.0
    terminated_ok   = trace["terminated_reason"] == "end_turn"
    passed          = terminated_ok and not missing
    return passed, hit, missing, hit_rate


EVAL_RESULTS_DIR = "eval_results"


def main():
    results = []
    eval_start = time.monotonic()
    timestamp = datetime.now(timezone.utc)

    for case in EVAL_CASES:
        print(f"\n[{case['id']}] Running...")
        try:
            trace = run(OWNER, REPO, case["question"])
            passed, hit, missing, hit_rate = check(trace, case["must_contain"])
            case_duration = trace["duration_seconds"]
        except Exception as exc:
            passed = False
            hit = []
            missing = case["must_contain"]
            hit_rate = 0.0
            case_duration = 0.0
            trace = {"terminated_reason": "error", "final_answer": str(exc), "total_cost_usd": 0}
            print(f"  ERROR: {exc}")

        status = "PASS" if passed else "FAIL"
        print(f"  {status}  |  hit rate: {hit_rate:.0%}  ({len(hit)}/{len(case['must_contain'])} keywords)")
        print(f"  hit:     {hit or 'none'}")
        print(f"  missing: {missing or 'none'}")
        print(f"  Cost: ${trace['total_cost_usd']}  |  Terminated: {trace['terminated_reason']}")
        results.append({
            "id": case["id"],
            "question": case["question"],
            "must_contain": case["must_contain"],
            "passed": passed,
            "hit": hit,
            "missing": missing,
            "hit_rate": hit_rate,
            "duration_seconds": case_duration,
        })

    passed_count = sum(1 for r in results if r["passed"])
    overall_hit_rate = sum(r["hit_rate"] for r in results) / len(results)
    duration = {
        "total": round(time.monotonic() - eval_start, 2),
        "sum_of_cases": round(sum(r["duration_seconds"] for r in results), 2),
    }

    print(f"\n{'='*40}")
    print(f"Passed:        {passed_count}/{len(results)}")
    print(f"Avg hit rate:  {overall_hit_rate:.0%}")
    print(f"Duration:      {duration['total']}s (wall)  /  {duration['sum_of_cases']}s (cases)")

    os.makedirs(EVAL_RESULTS_DIR, exist_ok=True)
    slug = timestamp.strftime("%Y%m%dT%H%M%S")
    output_path = os.path.join(EVAL_RESULTS_DIR, f"eval_{OWNER}_{REPO}_{slug}.json")
    with open(output_path, "w") as f:
        json.dump({
            "owner": OWNER,
            "repo": REPO,
            "timestamp": timestamp.isoformat(),
            "duration": duration,
            "summary": {
                "passed": passed_count,
                "total": len(results),
                "avg_hit_rate": overall_hit_rate,
            },
            "cases": results,
        }, f, indent=2)

    sys.exit(0 if passed_count == len(results) else 1)


if __name__ == "__main__":
    main()
