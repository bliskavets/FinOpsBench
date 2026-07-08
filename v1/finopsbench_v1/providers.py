"""LLM provider resolution shared by the pipeline and the evaluation harness.

Model names are routed to providers as follows:

* ``openrouter/<vendor>/<model>`` -- served through OpenRouter's
  OpenAI-compatible API (``OPENROUTER_API_KEY`` must be set); the
  ``openrouter/`` prefix is stripped before the request.
* ``claude-*`` -- Anthropic API (``ANTHROPIC_API_KEY``).
* ``local=True`` -- an OpenAI-compatible server on ``localhost:8000``
  (e.g. vLLM), unless an explicit ``api_base`` is given.
* an explicit ``api_base`` -- any OpenAI-compatible endpoint.
* anything else -- the OpenAI API (``OPENAI_API_KEY``).
"""

import os
from dataclasses import dataclass
from typing import Optional

OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"
LOCAL_API_BASE = "http://localhost:8000/v1"


@dataclass(frozen=True)
class ProviderSpec:
    """A resolved provider decision: which client to build and how."""

    kind: str  # "openai" | "openai_like" | "anthropic"
    model: str
    api_base: Optional[str] = None
    api_key_env: Optional[str] = None


def resolve_provider(model: str, *, local: bool = False, api_base: Optional[str] = None) -> ProviderSpec:
    """Map a model name (plus flags) to a :class:`ProviderSpec`.

    Pure function -- safe to unit-test without any provider SDKs installed.
    """
    if model.startswith("openrouter/"):
        return ProviderSpec(
            kind="openai_like",
            model=model.removeprefix("openrouter/"),
            api_base=api_base or OPENROUTER_API_BASE,
            api_key_env="OPENROUTER_API_KEY",
        )
    if model.startswith("claude"):
        return ProviderSpec(kind="anthropic", model=model)
    if local or api_base is not None:
        return ProviderSpec(
            kind="openai_like",
            model=model,
            api_base=api_base or LOCAL_API_BASE,
            api_key_env="OPENAI_API_KEY",
        )
    return ProviderSpec(kind="openai", model=model)


def make_llm(model: str, *, local: bool = False, api_base: Optional[str] = None, **kwargs):
    """Instantiate a LlamaIndex LLM for *model* according to the routing rules."""
    spec = resolve_provider(model, local=local, api_base=api_base)

    if spec.kind == "anthropic":
        from llama_index.llms.anthropic import Anthropic

        return Anthropic(model=spec.model, **kwargs)

    if spec.kind == "openai_like":
        from llama_index.llms.openai_like import OpenAILike

        api_key = os.environ.get(spec.api_key_env or "", "token-local")
        return OpenAILike(
            model=spec.model,
            api_base=spec.api_base,
            api_key=api_key,
            is_chat_model=True,
            is_function_calling_model=True,
            **kwargs,
        )

    from llama_index.llms.openai import OpenAI

    return OpenAI(model=spec.model, **kwargs)
