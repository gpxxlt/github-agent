"""GitHub analysis agent — drives the Anthropic tool-use loop."""

import json
import os
import time
from datetime import datetime, timezone

import anthropic
from anthropic.types import MessageParam

from tools import TOOL_REGISTRY, TOOLS

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5")
INPUT_COST = {
    "claude-opus-4-7":   5,
    "claude-sonnet-4-6": 3,
    "claude-haiku-4-5":  1,
}
OUTPUT_COST = {
    "claude-opus-4-7":   25,
    "claude-sonnet-4-6": 15,
    "claude-haiku-4-5":  5,
}
MAX_STEPS = 5
MAX_OUTPUT_TOKENS = 2048
TRACES_DIR = "traces"

client = anthropic.Anthropic()

SYSTEM_PROMPT = """
    You are an experienced GitHub repository analyst.
    You are tasked to answer questions related, but not limited to: repo health, momentum, contributor patterns, and development direction.
    Use the provided tools to fetch data from the GitHub API. 
    Reason step-by-step: decide which tool to call, interpret the result, then decide whether another call is needed.
    When you have enough data, synthesize a clear, specific answer grounded in the numbers you retrieved.
    Do not speculate beyond what the data shows.
"""


def execute_tool(name: str, inputs: dict) -> dict | list | str:
    fn = TOOL_REGISTRY.get(name)
    if fn is None:
        return {"error": f"Unknown tool: {name}"}
    try:
        return fn(**inputs)
    except Exception as exc:
        return {"error": str(exc)}


def run(owner: str, repo: str, question: str) -> dict:
    start = time.monotonic()
    query_prompt = f'''
        - Onwer: {owner}
        - Repo: {repo}
        - Question: {question}
    '''
    messages: list[MessageParam] = [{"role": "user", "content": query_prompt}]
    steps = []
    total_input_tokens = 0
    total_output_tokens = 0
    terminated_reason = "max_steps"
    final_answer = None

    for step_num in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens

        step_record = {
            "step": step_num,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stop_reason": response.stop_reason,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "tool_calls": [],
            "tool_results": [],
            "text_output": None,
        }

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if block.type == "text":
                    final_answer = block.text
                    step_record["text_output"] = block.text
            steps.append(step_record)
            terminated_reason = "end_turn"
            break

        elif response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    step_record["tool_calls"].append({"name": block.name, "input": block.input})
                    step_record["tool_results"].append({"name": block.name, "result": result})
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })
            messages.append({"role": "user", "content": tool_results})
            
        elif response.stop_reason == "max_tokens":
            pass
        
        elif response.stop_reason == "pause_turn":
            pass
        
        elif response.stop_reason == "refusal":
            pass

        steps.append(step_record)

    duration = time.monotonic() - start

    # Sonnet pricing as of 2026: $3/$15 per 1M tokens in/out
    # See https://platform.claude.com/docs/en/about-claude/pricing
    cost_usd = (total_input_tokens * INPUT_COST[MODEL] + total_output_tokens * OUTPUT_COST[MODEL]) / 1_000_000

    trace = {
        "query": question,
        "repo": f"{owner}/{repo}",
        "model": MODEL,
        "steps": steps,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "total_cost_usd": round(cost_usd, 6),
        "duration_seconds": round(duration, 2),
        "final_answer": final_answer,
        "terminated_reason": terminated_reason,
    }

    os.makedirs(TRACES_DIR, exist_ok=True)
    slug = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    trace_path = os.path.join(TRACES_DIR, f"trace_{owner}_{repo}_{slug}.json")
    with open(trace_path, "w") as f:
        json.dump(trace, f, indent=2)

    return trace


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 4:
        print("Usage: python agent.py <owner> <repo> '<question>'")
        sys.exit(1)

    owner_arg, repo_arg, question_arg = sys.argv[1], sys.argv[2], sys.argv[3]
    result = run(owner_arg, repo_arg, question_arg)
    print("\n--- ANSWER ---")
    print(result["final_answer"])
    print("\n--- STATS ---")
    print(f"Steps:          {len(result['steps'])}")
    print(f"Tokens:         {result['total_input_tokens']} in / {result['total_output_tokens']} out")
    print(f"Estimated Cost: ${result['total_cost_usd']}")
    print(f"Duration:       {result['duration_seconds']}s")
