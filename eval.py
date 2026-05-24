"""Eval harness — runs a fixed question set and reports pass/fail."""

import json
import sys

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


def _check(trace: dict, must_contain: list[str]) -> tuple[bool, list[str]]:
    answer = (trace.get("final_answer") or "").lower()
    missing = [kw for kw in must_contain if kw not in answer]
    terminated_ok = trace["terminated_reason"] == "end_turn"
    passed = terminated_ok and not missing
    return passed, missing


def main():
    results = []
    for case in EVAL_CASES:
        print(f"\n[{case['id']}] Running...")
        try:
            trace = run(OWNER, REPO, case["question"])
            passed, missing = _check(trace, case["must_contain"])
        except Exception as exc:
            passed = False
            missing = []
            trace = {"terminated_reason": "error", "final_answer": str(exc), "total_cost_usd": 0}
            print(f"  ERROR: {exc}")

        status = "PASS" if passed else "FAIL"
        print(f"  {status}  |  missing keywords: {missing or 'none'}")
        print(f"  Cost: ${trace['total_cost_usd']}  |  Terminated: {trace['terminated_reason']}")
        results.append({"id": case["id"], "passed": passed, "missing": missing})

    passed_count = sum(1 for r in results if r["passed"])
    print(f"\n{'='*40}")
    print(f"Result: {passed_count}/{len(results)} passed")

    with open("eval_results.json", "w") as f:
        json.dump(results, f, indent=2)

    sys.exit(0 if passed_count == len(results) else 1)


if __name__ == "__main__":
    main()
