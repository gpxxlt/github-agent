"""Code-based grader: keyword matching and tool-call verification."""

from .schema import Case


def run_check(trace: dict, case: Case) -> dict:
    """Grade a single trace against a case using rule-based checks.

    Verifies:
    - final_answer contains all expected_keywords
    - all expected_tools were called at least once
    - agent terminated with end_turn (not max_steps or error)

    Returns a dict with pass/fail, keyword hits, and tool-call coverage.
    """
    answer = (trace.get("final_answer") or "").lower()
    terminated_ok = trace.get("terminated_reason") == "end_turn"

    hit     = [kw for kw in case.expected_keywords if kw in answer]
    missing = [kw for kw in case.expected_keywords if kw not in answer]
    hit_rate = len(hit) / len(case.expected_keywords) if case.expected_keywords else 1.0

    called_tools: set[str] = set()
    for step in trace.get("steps", []):
        for tc in step.get("tool_calls", []):
            called_tools.add(tc["name"])

    missing_tools = [t for t in case.expected_tools if t not in called_tools]
    tools_ok = not missing_tools

    passed = terminated_ok and not missing and tools_ok

    return {
        "id":            case.id,
        "passed":        passed,
        "terminated_ok": terminated_ok,
        "hit":           hit,
        "missing":       missing,
        "hit_rate":      hit_rate,
        "called_tools":  sorted(called_tools),
        "missing_tools": missing_tools,
        "tools_ok":      tools_ok,
    }
