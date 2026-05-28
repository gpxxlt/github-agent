"""Factory for creating LLM provider clients with a uniform interface."""

import os
from typing import Literal

import anthropic

Provider = Literal["anthropic", "deepseek"]


def create_client(provider: Provider = "anthropic") -> anthropic.Anthropic:
    """Return a configured API client for the given provider.

    DeepSeek uses an OpenAI-compatible API; a thin adapter will be needed
    before it can be wired into agent.py's message loop.
    """
    if provider == "anthropic":
        return anthropic.Anthropic()
    elif provider == "deepseek":
        raise NotImplementedError("DeepSeek provider not yet implemented")
    else:
        raise ValueError(f"Unknown provider: {provider}")
