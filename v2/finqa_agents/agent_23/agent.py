#!/usr/bin/env python3
"""
agent.py
~~~~~~~~
Operational agent for the "JP Morgan Chase – SFAS 140" synthetic environment.

The file exposes a CLI that executes a Tool-Calling LLM agent (via the
*smolagents* package) or – if the special model name ``offline`` is passed – a
built-in deterministic solver.  The agent can interact only through the
high-level helper functions defined in ``tools_augmented.py``; no direct SQL is
possible.

This version fixes the JSON-schema generation error raised by *smolagents* in
previous runs.  All ``@tool``-decorated wrappers now follow **Google-style
 docstrings** with explicit *Args* / *Returns* sections so that the library can
successfully derive type-information.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 1. Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – should be available in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# 2. Domain-specific helpers – imported from augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_transaction_categories,
    get_category_code_by_keyword,
    get_notional_by_year_and_code,
    get_other_metrics_for_year,  # distractor
)

###############################################################################
# 3. Wrap helpers with @tool – **Google-style** docstrings are mandatory so
#    that smolagents can infer OpenAI-function schemas without error.
###############################################################################


@_make_tool
def list_transaction_categories_tool() -> List[Dict[str, Any]]:  # type: ignore[name-defined]
    """Retrieve all transaction-category records.

    Returns:
        List[Dict[str, Any]]: Each element contains the keys ``category_id``,
        ``code`` and ``description``.
    """
    return list_transaction_categories()


@_make_tool
def get_category_code_by_keyword_tool(keyword: str) -> Optional[str]:  # type: ignore[name-defined]
    """Find the *code* of the first transaction category whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to look for in category descriptions
            (e.g. "purchase" or "sale").

    Returns:
        Optional[str]: The matching category code such as ``"PUR"`` – or
        ``None`` if no match exists.
    """
    return get_category_code_by_keyword(keyword)


@_make_tool
def get_notional_by_year_and_code_tool(year: int, code: str) -> Optional[float]:  # type: ignore[name-defined]
    """Fetch the notional amount for a given calendar *year* and category *code*.

    Args:
        year: Four-digit calendar year (e.g. 2003).
        code: Category code obtained via
            :pyfunc:`get_category_code_by_keyword_tool` (e.g. "PUR").

    Returns:
        Optional[float]: Notional amount in **US$ billions** or ``None`` if no
        data are available.
    """
    return get_notional_by_year_and_code(year, code)


@_make_tool
def get_other_metrics_for_year_tool(year: int) -> List[Dict[str, Any]]:  # type: ignore[name-defined]
    """Return miscellaneous (mostly irrelevant) metrics for *year*.

    Args:
        year: Calendar year for which to obtain assorted metrics.

    Returns:
        List[Dict[str, Any]]: Each dict includes keys such as ``metric_name``
        and ``metric_value``.
    """
    return get_other_metrics_for_year(year)


# The set of tools exposed to the agent ------------------------------------------------
TOOLS: List[Tool] = [
    list_transaction_categories_tool,
    get_category_code_by_keyword_tool,
    get_notional_by_year_and_code_tool,
    get_other_metrics_for_year_tool,  # distractor
]

# ---------------------------------------------------------------------------
# 4. Offline deterministic answer (for testing & "offline" mode)
# ---------------------------------------------------------------------------
try:
    _code_pur = get_category_code_by_keyword("purchase")
    _code_sal = get_category_code_by_keyword("sale")
    _pur_2003 = get_notional_by_year_and_code(2003, _code_pur)  # type: ignore[arg-type]
    _sal_2003 = get_notional_by_year_and_code(2003, _code_sal)  # type: ignore[arg-type]
    OFFLINE_ANSWER: str = str(int(_pur_2003 - _sal_2003))  # type: ignore[operator]
except Exception:  # pragma: no cover – should not happen
    OFFLINE_ANSWER = "UNKNOWN"


# ---------------------------------------------------------------------------
# 5. Helper – build a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier (e.g. "gpt-3.5-turbo-0613").  Use
            "offline" to trigger deterministic execution.
        api_key: API key understood by the backend (ignored in offline mode).
        api_base: Alternative base URL (optional).

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 6. CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative script
    """Run the agent (or the offline solver) and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------- offline deterministic path ----------------
    if args.model_name.lower() == "offline":
        final_answer = OFFLINE_ANSWER
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "answer": final_answer,
            "explanation": "Computed deterministically via the same tools an LLM would call.",
        }
    else:
        # ---------------- LLM path ----------------
        agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "output": result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
            ],
        }

    # Persist artefacts
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
