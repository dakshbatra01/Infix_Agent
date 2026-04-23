"""
LLM Factory — single place to configure the chat model.

Set in .env:
  LLM_PROVIDER=groq          # or: openai (default)
  GROQ_API_KEY=gsk-...
  GROQ_MODEL=llama3-70b-8192  # or any Groq model
  OPENAI_API_KEY=sk-...
  OPENAI_MODEL=gpt-4o-mini

Usage in nodes:
  from agent.llm import get_llm
  llm = get_llm(temperature=0, max_tokens=10)
"""
from __future__ import annotations

import os
from langchain_core.language_models import BaseChatModel


def get_llm(temperature: float = 0.7, max_tokens: int = 300) -> BaseChatModel:
    """Return a configured chat LLM based on LLM_PROVIDER env var."""
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            api_key=os.getenv("GROQ_API_KEY"),
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=temperature,
            max_tokens=max_tokens,
        )

    # default: openai
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=temperature,
        max_tokens=max_tokens,
    )
