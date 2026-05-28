"""GitHub API tool implementations and their JSON-schema definitions for Claude."""

import os
from datetime import datetime, timedelta, timezone

import requests
from anthropic.types import ToolParam

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
BASE = "https://api.github.com"



'''Wrapper functions, layered on top of Github API calls and prefixed with underscore'''
def _get_obj(path: str, params: dict | None = None) -> dict:
    resp = requests.get(f"{BASE}{path}", headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _get_list(path: str, params: dict | None = None) -> list[dict]:
    resp = requests.get(f"{BASE}{path}", headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()



'''Implementations of tools used by agents'''
def get_repo_metadata(owner: str, repo: str) -> dict:
    data = _get_obj(f"/repos/{owner}/{repo}")
    return {
        "full_name": data["full_name"],
        "description": data.get("description"),
        "stars": data["stargazers_count"],
        "forks": data["forks_count"],
        "open_issues": data["open_issues_count"],
        "language": data.get("language"),
        "created_at": data["created_at"],
        "updated_at": data["updated_at"],
        "pushed_at": data["pushed_at"],
        "license": data.get("license", {}).get("name") if data.get("license") else None,
        "topics": data.get("topics", []),
    }


def get_contributors(owner: str, repo: str, limit: int = 10) -> list[dict]:
    data = _get_list(f"/repos/{owner}/{repo}/contributors", params={"per_page": limit})
    # GitHub API sorts by commit count descending natively
    return [
        {
            "login": c["login"], 
            "contributions": c["contributions"], 
            "profile": c["html_url"]
        }
        for c in data[:limit]
    ]


def get_recent_commits(owner: str, repo: str, days: int = 30) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    # per_page restricting to return the first page, the most recent 100 commits
    data = _get_list(f"/repos/{owner}/{repo}/commits", params={"since": since, "per_page": 100})
    return [
        {
            "sha": c["sha"][:7],
            "author": c["commit"]["author"]["name"],
            "date": c["commit"]["author"]["date"],
            "message": c["commit"]["message"].splitlines()[0],
        }
        for c in data
    ]


def get_issues_summary(owner: str, repo: str, state: str = "open", days: int = 30) -> dict:
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    data = _get_list(
        f"/repos/{owner}/{repo}/issues",
        params={"state": state, "since": since, "per_page": 100},
    )
    
    # Pull requests count towards issues, so filter them out
    issues = [item for item in data if "pull_request" not in item]
    label_counts: dict[str, int] = {}
    for issue in issues:
        for label in issue.get("labels", []):
            label_counts[label["name"]] = label_counts.get(label["name"], 0) + 1
    sorted_labels = sorted(label_counts.items(), key=lambda x: x[1], reverse=True)
    
    return {
        "state": state,
        "days_window": days,
        "count": len(issues),
        "labels": [{"label": k, "count": v} for k, v in sorted_labels],
    }


def get_recent_prs(owner: str, repo: str, state: str = "closed", days: int = 30) -> list[dict]:
    data = _get_list(
        f"/repos/{owner}/{repo}/pulls",
        params={"state": state, "sort": "updated", "direction": "desc", "per_page": 100},
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    results = []
    for pr in data:
        updated = datetime.fromisoformat(pr["updated_at"].replace("Z", "+00:00"))
        if updated < cutoff: # We require the response to sort by update time
            break
        results.append({
            "number": pr["number"],
            "title": pr["title"],
            "author": pr["user"]["login"],
            "state": pr["state"],
            "merged": pr.get("merged_at") is not None,
            "created_at": pr["created_at"],
            "updated_at": pr["updated_at"],
        })
    return results



'''Tool schemas, this is what Claude sees for each tool defined above'''
TOOLS: list[ToolParam] = [
    {
        "name": "get_repo_metadata",
        "description": (
            '''
                Returns basic metadata for a GitHub repository: repo name, repo description, 
                star count, fork count, open issue count, primary coding language, creation date, 
                last push date, license, and topics. 
                Use this first to orient the agent to the repo's scale and activity level.
            '''
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string", "description": "GitHub username or org name."},
                "repo": {"type": "string", "description": "Repository name."},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_contributors",
        "description": """
            Returns the top contributors to a repository ranked by commit count,
            including their GitHub login and total contributions.
            Use to identify who drives the project, assess bus-factor risk, and route 
            to each contributor's information if necessary.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "description": "Max contributors to return (default 10, max 100).",
                    "default": 10,
                },
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_recent_commits",
        "description": """
            Returns commits made within the last N days (default 30), including author name, date,
            and the first line of the commit message.
            Use to assess commit frequency, identify active contributors, and understand
            recent development focus areas from commit messages.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "days": {
                    "type": "integer",
                    "description": "Look-back window in days (default 30).",
                    "default": 30,
                },
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_issues_summary",
        "description": """
            Returns a count of issues (not PRs) updated within the last N (default 30) days and all labels
            by frequency. Filters out pull requests automatically.
            Use to gauge project health, common pain points, and maintainence responsiveness. May also use to 
            assess dynamics between community and developers.
            Note that this tool returns only items on the first page, with max 100 items on each page.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "state": {
                    "type": "string",
                    "enum": ["open", "closed", "all"],
                    "description": "Issue state filter (default 'open').",
                    "default": "open",
                },
                "days": {
                    "type": "integer",
                    "description": "Look-back window in days (default 30).",
                    "default": 30,
                },
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_recent_prs",
        "description": """
            Returns pull requests updated within the last N (default 30) days, including title, author,
            state, and whether the PR was merged.
            Use to understand the recent direction of development, review throughput, and openess of the project.
            Note that this tool returns only items on the first page, with max 100 items on each page.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "state": {
                    "type": "string",
                    "enum": ["open", "closed", "all"],
                    "description": "PR state filter (default 'closed').",
                    "default": "closed",
                },
                "days": {
                    "type": "integer",
                    "description": "Look-back window in days (default 30).",
                    "default": 30,
                },
            },
            "required": ["owner", "repo"],
        },
    },
]


TOOL_REGISTRY = {
    "get_repo_metadata": get_repo_metadata,
    "get_contributors": get_contributors,
    "get_recent_commits": get_recent_commits,
    "get_issues_summary": get_issues_summary,
    "get_recent_prs": get_recent_prs,
}
