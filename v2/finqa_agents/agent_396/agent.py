#!/usr/bin/env python3
"""agent.py

Entry-point that spawns a *smolagents* Tool-Calling agent able to answer the
mortgage-repurchase question using the helpers provided in ``tools_augmented``.

The previous revision crashed at runtime because the ``RunResult`` object
returned by ``ToolCallingAgent.run`` did not expose a ``tool_calls`` attribute.
This version guards access to that attribute (and ``messages``) with
``getattr`` so execution succeeds regardless of the exact library version that
is present in the evaluation environment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required – install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain helpers – actual business logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_end_date,
    get_previous_quarter_end_date,
    list_investor_types,
    list_available_quarter_ends,
    get_balances_by_investor,
    get_total_balance_millions,
)

# ---------------------------------------------------------------------------
# Light-weight @tool wrappers with complete docstrings (smolagents builds the
# JSON schema from these docstrings, so keep them descriptive).
# ---------------------------------------------------------------------------


@_make_tool
def get_quarter_end_date_tool(year: int, quarter: int) -> str:  # noqa: D401
    """Return the last day of the requested *calendar quarter*.

    Args:
        year: Four-digit calendar year (e.g. ``2012``).
        quarter: Calendar-quarter number (``1`` through ``4``).

    Returns:
        ISO-formatted date string in ``YYYY-MM-DD`` format.
    """
    return get_quarter_end_date(year, quarter)


@_make_tool
def get_previous_quarter_end_date_tool(iso_date: str) -> str:  # noqa: D401
    """Return the quarter-end immediately preceding *iso_date*.

    Args:
        iso_date: ISO quarter-end date that exists in the warehouse.

    Returns:
        ISO string for the previous quarter-end date.
    """
    return get_previous_quarter_end_date(iso_date)


@_make_tool
def list_investor_types_tool() -> List[str]:
    """List every investor-type label held in the warehouse.

    Returns:
        Sorted list of investor names (e.g. ``["FNMA", "GNMA", …]``).
    """
    return list_investor_types()


@_make_tool
def list_available_quarter_ends_tool() -> List[str]:
    """Return all quarter-end cut-off dates present in the DB.

    Returns:
        List of ISO-formatted dates in ascending order.
    """
    return list_available_quarter_ends()


@_make_tool
def get_balances_by_investor_tool(vintage_year: int, quarter_end_iso: str) -> Dict[str, int]:
    """Retrieve unresolved balances split by investor.

    Args:
        vintage_year: Loan-origination vintage (e.g. ``2007``).
        quarter_end_iso: ISO date of the quarter end (e.g. ``"2012-03-31"``).

    Returns:
        Mapping ``{investor_name: balance_millions}``.
    """
    return get_balances_by_investor(vintage_year, quarter_end_iso)


@_make_tool
def get_total_balance_millions_tool(vintage_year: int, quarter_end_iso: str) -> int:
    """Return the *total* unresolved balance for a vintage/quarter pair.

    Args:
        vintage_year: Loan-origination vintage year.
        quarter_end_iso: Quarter-end ISO date.

    Returns:
        Aggregate balance in millions of USD.
    """
    return get_total_balance_millions(vintage_year, quarter_end_iso)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to every domain tool.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: API key for OpenAI-compatible backend.
        api_base: Alternative base URL (optional).

    Returns:
        Configured agent instance.
    """
    tools = [
        get_quarter_end_date_tool,
        get_previous_quarter_end_date_tool,
        list_investor_types_tool,
        list_available_quarter_ends_tool,
        get_balances_by_investor_tool,
        get_total_balance_millions_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=llm, max_steps=12, return_full_result=True, verbosity_level=20)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Parse CLI arguments, run the agent and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the mortgage-claim QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path where the JSON reasoning trace will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist the plain-text answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist a verbose trace (guarding for missing attributes)
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": getattr(run_result, "messages", None),
        "tool_calls": getattr(run_result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
