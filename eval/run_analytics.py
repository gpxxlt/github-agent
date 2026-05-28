"""Aggregate grading results and print a final eval report."""


def run_analytics(
    check_results: list[dict] | None,
    judge_results: list[dict] | None,
) -> dict:
    """Produce a summary report from code-grade and/or model-grade results.

    Either argument may be None when that grading pass was skipped.
    Returns the assembled report dict.
    """
    report: dict = {"check": None, "judge": None}

    if check_results:
        total    = len(check_results)
        passed   = sum(1 for r in check_results if r.get("passed"))
        avg_hit  = sum(r.get("hit_rate", 0.0) for r in check_results) / total
        report["check"] = {
            "passed":       passed,
            "total":        total,
            "avg_hit_rate": round(avg_hit, 4),
            "cases":        check_results,
        }
        print(f"\nCode-grade:  {passed}/{total} passed  (avg keyword hit rate {avg_hit:.0%})")

    if judge_results:
        report["judge"] = {"cases": judge_results}
        print(f"\nModel-grade: {len(judge_results)} cases scored (not yet implemented)")

    if not check_results and not judge_results:
        print("\nNo grading results to report.")

    return report
