"""Single-tool eval cases: each question can be answered by calling one primary tool."""

from ..schema import Case

CASES: list[Case] = [
    Case(
        id="momentum",
        owner="anthropics",
        repo="claude-cookbooks",
        question="Is anthropics/claude-cookbooks gaining or losing momentum over the last 6 months?",
        suite="single",
        dimension="clean_data",
        expected_keywords=["commit", "star", "contributor", "momentum"],
        expected_tools=["get_repo_metadata", "get_recent_commits", "get_contributors"],
    ),
    Case(
        id="top_contributors",
        owner="anthropics",
        repo="claude-cookbooks",
        question="Who are the top contributors to anthropics/claude-cookbooks and what areas do they work in?",
        suite="single",
        dimension="clean_data",
        expected_keywords=["contributor", "commit"],
        expected_tools=["get_contributors"],
    ),
    Case(
        id="maintainer_burnout",
        owner="anthropics",
        repo="claude-cookbooks",
        question="Are there signs of maintainer burnout in anthropics/claude-cookbooks?",
        suite="single",
        dimension="ambiguous_routing",
        expected_keywords=["issue", "commit", "contributor"],
        expected_tools=["get_contributors", "get_recent_commits", "get_issues_summary"],
    ),
    Case(
        id="recent_direction",
        owner="anthropics",
        repo="claude-cookbooks",
        question="What is the recent direction of development in anthropics/claude-cookbooks based on merged PRs?",
        suite="single",
        dimension="clean_data",
        expected_keywords=["pr", "pull request", "merge"],
        expected_tools=["get_recent_prs"],
    ),
    Case(
        id="contribution_trend",
        owner="anthropics",
        repo="claude-cookbooks",
        question="Is there a recent trend of more or fewer contributions into anthropics/claude-cookbooks?",
        suite="single",
        dimension="clean_data",
        expected_keywords=["commit", "contributor", "trend"],
        expected_tools=["get_recent_commits", "get_contributors"],
    ),
]
