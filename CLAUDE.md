# GitHub Agent MVP — Build Spec

Reference implementation for tool-use loop: https://github.com/anthropics/claude-cookbooks/blob/main/tool_use/customer_service_agent.ipynb

---

## Scope

**Goal**: A data-analysis agent that answers questions about a GitHub repository by autonomously calling the GitHub API through tools, with trace logging and a small eval harness.

**Use case (single, narrow)**: Given a GitHub repo (e.g., `anthropics/claude-cookbooks`), the agent analyzes its state and recent activity to answer questions about health, momentum, contributor patterns, and direction.

Example queries the agent must handle:
- "Is X gaining or losing momentum over the last 6 months?"
- "Who are the top contributors and what areas do they work in?"
- "Are there signs of maintainer burnout?"
- "What's the recent direction of development based on merged PRs?"
- "Is there a recent trends for more contributions into this repo?"
- "What's the working style of the team based on commit history?"

The agent should compose multi-step reasoning across multiple GitHub endpoints.

### Components to build

1. **3–4 fine-grained tools** wrapping the GitHub API:
   - `get_repo_metadata(owner, repo)` — basic info, stars, forks, language, dates
   - `get_contributors(owner, repo, limit)` — top contributors with commit counts
   - `get_recent_commits(owner, repo, days)` — commits in time window with messages
   - `get_issues_summary(owner, repo, state, days)` — issue counts, ages, top labels
   - (Optional: `get_recent_prs(...)` for direction questions)

2. **Agent loop** in plain Python — a `while` loop driving the Anthropic Messages API, handling `tool_use` blocks, executing the tool, returning `tool_result`, until `stop_reason == "end_turn"` or `MAX_STEPS` is reached. **No framework.**

3. **Trace logging** to JSON files — one trace per query.

4. **Eval harness** — list of 5–10 hand-written question/expected-answer pairs; script that runs the agent against each, dumps the trace, reports pass/fail.

### Explicitly OUT of scope

- UI (CLI / notebook only — no Streamlit, no web app)
- Deployment / hosting
- Multiple use cases
- LangChain, LlamaIndex, LangGraph, any agent framework
- Vector DB / RAG
- LangSmith, Helicone, any hosted observability
- Star history over time (requires GitHub Archive / BigQuery — defer)
- Multi-agent designs

---

## Tech stack

- **Python** 3.11+
- **`anthropic` SDK** — model name as a swappable config variable (Sonnet-class is fine)
- **`requests` or `httpx`** for GitHub API
- **Auth**: env vars `GITHUB_TOKEN`, `ANTHROPIC_API_KEY`
- **Persistence**: plain JSON files in `traces/`
- **Deps**: `uv` or `pip + requirements.txt`

Do not install any agent framework or observability SaaS.

---

## Key definitions

### Tool
A function with a JSON-schema description that the LLM can decide to call. Each tool definition has:
- `name`
- `description` — what the LLM reads to decide whether to use it. Write it like a precise function docstring. Description quality dominates everything else.
- `input_schema` — JSON Schema with `properties` and `required`

The LLM never executes the tool — it emits a `tool_use` block; application code runs the function and returns a `tool_result`.

Principles: fine-grained over god-functions, return JSON-serializable structured data not free-form text.

### Agent loop

```python
messages = [{"role": "user", "content": user_question}]

for step in range(MAX_STEPS):
    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        tools=TOOLS,
        messages=messages,
    )
    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "end_turn":
        break

    if response.stop_reason == "tool_use":
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = execute_tool(block.name, block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })
        messages.append({"role": "user", "content": tool_results})
```

`MAX_STEPS` cap: start at 10. Verify SDK details against current docs before relying on this skeleton.

### Trace logging
Per-query JSON capturing every step. Minimum fields:
- `query` — input question
- `steps` — list of per-step records: LLM output content, tool calls, tool results, tokens in/out, timestamp
- `total_tokens` — aggregated input/output
- `total_cost_usd` — based on current pricing
- `duration_seconds`
- `final_answer`
- `terminated_reason` — `end_turn` | `max_steps` | `error`

Purpose: debuggability and eval. When the agent answers wrong, the trace must reveal whether the issue was planning, tool selection, tool implementation, or data.

---

## GitHub API essentials

- **Auth**: `Authorization: Bearer <GITHUB_TOKEN>` header. Classic or fine-grained PAT both work.
- **Rate limit**: 5,000 req/hr authenticated. Be mindful during repeated eval runs.
- **Key endpoints**:
  - `GET /repos/{owner}/{repo}` — metadata
  - `GET /repos/{owner}/{repo}/contributors` — contributors
  - `GET /repos/{owner}/{repo}/commits?since=<ISO8601>` — commits
  - `GET /repos/{owner}/{repo}/issues?state=...&since=...` — **note: also returns PRs**. Filter out items where `pull_request` field is present to get issues only.
  - `GET /repos/{owner}/{repo}/pulls?state=...` — PRs
- **Pagination**: default 30/page, use `per_page=100`; for MVP, first page is acceptable.


---

# Coding Guidelines

0. Before any file deletion, always ask me first. Do not silently delete anything even if you think it unnecessary.
1. Match the style, naming, and patterns of the existing codebase before introducing new conventions.
2. Prefer small, focused changes; don't refactor unrelated code unless asked.
3. Read related files before editing — understand callers and dependencies first.
4. Write code that fails loudly: validate inputs, raise on unexpected state, avoid silent fallbacks.
5. No dead code, no commented-out blocks, no TODOs left behind. Delete what isn't used.
6. Add types and docstrings to public functions; skip obvious inline comments.
7. If a task is ambiguous, ask one clarifying question instead of guessing.
8. Surface assumptions and tradeoffs explicitly in your response, not just in code.

TO BE ADDED
