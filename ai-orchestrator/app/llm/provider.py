"""Multi-provider LLM factory — "multi-agent, even the free ones".

Agents depend on this factory, never on a concrete vendor SDK. Switch providers with env:

    LLM_PROVIDER=anthropic  LLM_MODEL=claude-opus-4-8        # paid, default
    LLM_PROVIDER=groq       LLM_MODEL=llama-3.3-70b-versatile # free tier
    LLM_PROVIDER=openrouter LLM_MODEL=meta-llama/llama-3.1-8b-instruct:free
    LLM_PROVIDER=ollama     LLM_MODEL=llama3.1               # local, no key

`get_chat_model()` returns a LangChain `BaseChatModel`, so every agent runs unchanged on any
provider. Vendor packages are imported lazily so a missing optional dependency only fails if you
actually select that provider.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.config import settings

# Sensible default model per provider, used when LLM_MODEL is left at its default.
_DEFAULT_MODELS = {
    "anthropic": "claude-opus-4-8",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "meta-llama/llama-3.1-8b-instruct:free",
    "ollama": "llama3.1",
}

# Which providers are free / open vs paid — surfaced via provider_info().
_FREE_PROVIDERS = {"groq", "openrouter", "ollama"}


@dataclass
class ProviderInfo:
    provider: str
    model: str
    is_free: bool


def _resolve_model(provider: str) -> str:
    """Use the explicit LLM_MODEL unless it's the anthropic default but a different
    provider is set."""
    model = settings.llm_model
    if provider != "anthropic" and model == _DEFAULT_MODELS["anthropic"]:
        return _DEFAULT_MODELS.get(provider, model)
    return model


def provider_info() -> ProviderInfo:
    """Resolved provider/model — safe to expose (no secrets)."""
    provider = settings.llm_provider.lower()
    return ProviderInfo(
        provider=provider,
        model=_resolve_model(provider),
        is_free=provider in _FREE_PROVIDERS,
    )


def get_chat_model(temperature: float = 0.2, **kwargs):
    """Build a LangChain chat model for the configured provider.

    Lazy-imports the vendor integration so unused providers need not be installed.
    """
    info = provider_info()
    provider, model = info.provider, info.model

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=model,
            temperature=temperature,
            api_key=settings.anthropic_api_key or None,
            **kwargs,
        )

    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=model, temperature=temperature, api_key=settings.groq_api_key or None, **kwargs
        )

    if provider == "openrouter":
        # OpenRouter speaks the OpenAI API; reuse the OpenAI client with a custom base URL.
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=settings.openrouter_api_key or None,
            base_url="https://openrouter.ai/api/v1",
            **kwargs,
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=model, temperature=temperature, base_url=settings.ollama_base_url, **kwargs
        )

    raise ValueError(
        f"Unknown LLM_PROVIDER={provider!r}. "
        f"Supported: anthropic, groq, openrouter, ollama."
    )
