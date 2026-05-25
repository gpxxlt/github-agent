# GitHub Agent

A data-analysis agent that answers questions about a GitHub repository using the Anthropic API and GitHub API.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Fill in your keys in `.env`, then load them before running any script:

```bash
source .env
```

## Project structure

```
agent.py        # tool-use loop, trace writing, CLI entry point
tools.py        # GitHub API functions + JSON schemas for Claude
eval.py         # runs several fixed questions and reports pass/fail
eval_results/   # per-eval JSON reports (git-ignored)
traces/         # per-query JSON traces (git-ignored)
traces_public/  # interesting JSON traces that show up in dev logs
dev_logs/       # notes taken during development
```

## Usage

Currently this project does not have a dedicated UI. 
To interact with the agent, input from the command line as follows:

```bash
python3 agent.py anthropics claude-cookbooks "Who are the top contributors?"
python3 agent.py microsoft playwright "What is the primary coding language of the repo?"
```

You can also edit eval questions in `eval.py`. Command for running the eval harness:

```bash
python3 eval.py
```
