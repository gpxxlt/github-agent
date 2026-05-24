# GitHub Agent

A data-analysis agent that answers questions about a GitHub repository using the Anthropic API and GitHub API.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Fill in your keys in `.env`, then load them:

```bash
export $(grep -v '^#' .env | xargs)
```

## Project structure

```
agent.py        # tool-use loop, trace writing, CLI entry point
tools.py        # GitHub API functions + JSON schemas for Claude
eval.py         # runs 5 fixed questions and reports pass/fail
traces/         # per-query JSON traces (git-ignored)
.env            # API keys (git-ignored)
```

## Usage

```bash
python3 agent.py anthropics claude-cookbooks "Who are the top contributors?"
```

Run the eval harness:

```bash
python3 eval.py
```
