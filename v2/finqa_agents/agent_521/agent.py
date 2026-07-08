#!/usr/bin/env python3
"""
agent.py – LLM-driven solution runner (smolagents)

Fixed version – previous revision crashed while serialising the verbose
`RunResult` payload because it attempted to JSON-encode complex objects such
as `ChatMessage`.  This edition serialises with `json.dumps(..., default=str)`
so that every non-serialisable object is stringified, eliminating the runtime
TypeError while still preserving useful debugging information.

The file wires the augmented tool-set (tools_augmented.py) into a
`ToolCallingAgent`, feeds it the system prompt and records both the plain
answer and a verbose JSON trace for later inspection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_share_quantity_by_category,
    compute_outstanding_shares,
    get_registered_holder_count,
    list_share_categories,
    get_holder_count_by_type,
    get_closing_price,
    compute_total_share_supply_including_preferred,
)

# ---------------------------------------------------------------------------
# Tool wrappers (each argument documented so smolagents can parse the doc-string)
# ---------------------------------------------------------------------------


@make_tool
def get_share_quantity_by_category_tool(date: str, category: str) -> int:  # noqa: D401
    """Return the number of *category* shares that exist on *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD), e.g. "2016-02-19".
        category: Share category such as "issued", "treasury", "preferred_A" …

    Returns:
        Quantity of shares belonging to *category* on *date*.
    """

    return get_share_quantity_by_category(date, category)


@make_tool
def compute_outstanding_shares_tool(date: str) -> int:  # noqa: D401
    """Return common shares outstanding for *date* (issued − treasury).

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD), e.g. "2016-02-19".

    Returns:
        The number of common shares outstanding on *date*.
    """

    return compute_outstanding_shares(date)


@make_tool
def get_registered_holder_count_tool(date: str) -> int:  # noqa: D401
    """Return number of *registered* holders recorded on *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Count of registered shareholders on *date*.
    """

    return get_registered_holder_count(date)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – present but not required for the answer
# ---------------------------------------------------------------------------


@make_tool
def list_share_categories_tool(date: str) -> List[str]:  # noqa: D401
    """List every share category that exists on *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Sorted list of share category strings present on *date*.
    """

    return list_share_categories(date)


@make_tool
def get_holder_count_by_type_tool(date: str, holder_type: str) -> int:  # noqa: D401
    """Return number of *holder_type* holders on *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).
        holder_type: Holder classification, e.g. "registered", "street".

    Returns:
        Count of holders of the specified *holder_type* on *date*.
    """

    return get_holder_count_by_type(date, holder_type)


@make_tool
def get_closing_price_tool(date: str) -> float:  # noqa: D401
    """Return the closing stock price (USD) for *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Closing price in USD.
    """

    return get_closing_price(date)


@make_tool
def compute_total_share_supply_including_preferred_tool(date: str) -> int:  # noqa: D401
    """Return total share supply (issued + treasury + preferred) for *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Aggregate number of all share classes on *date*.
    """

    return compute_total_share_supply_including_preferred(date)


# ---------------------------------------------------------------------------
# Agent-construction helper
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to every wrapper tool defined above."""

    tool_objs = [
        get_share_quantity_by_category_tool,
        compute_outstanding_shares_tool,
        get_registered_holder_count_tool,
        list_share_categories_tool,
        get_holder_count_by_type_tool,
        get_closing_price_tool,
        compute_total_share_supply_including_preferred_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# Offline deterministic fallback – used when model_name == "offline"
# ---------------------------------------------------------------------------

def _compute_answer_offline() -> str:
    """Compute the correct answer locally (no LLM required)."""

    snap = "2016-02-19"
    average = round(
        compute_outstanding_shares(snap) / get_registered_holder_count(snap)
    )
    return str(average)


# ---------------------------------------------------------------------------
# Helper: serialise RunResult robustly
# ---------------------------------------------------------------------------

def _serialise_run_result(result) -> str:  # noqa: D401
    """Return *result* as JSON; objects that are not JSON serialisable are cast to str."""

    return json.dumps(result, default=str, indent=2)


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (or the offline shortcut) and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", required=True)
    parser.add_argument("--api_key")
    parser.add_argument("--api_base")
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ── Offline deterministic path ─────────────────────────────────────────
    if args.model_name.lower() == "offline":
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "thought": "Computed deterministically without contacting an LLM.",
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))
        return

    # ── Online LLM path ───────────────────────────────────────────────────
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    run_result = agent.run(system_prompt)
    final_answer = str(run_result.output).strip()

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(_serialise_run_result(run_result))


if __name__ == "__main__":
    main()
