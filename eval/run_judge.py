"""Model-based grader: LLM-as-judge scoring."""

from .schema import Case


def run_judge(trace: dict, case: Case) -> dict:
    """Grade a single trace using an LLM as a judge.

    Not yet implemented. Returns a placeholder dict.
    """
    return {
        "id":        case.id,
        "score":     None,
        "rationale": None,
    }
