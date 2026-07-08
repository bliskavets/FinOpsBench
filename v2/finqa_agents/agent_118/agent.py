#!/usr/bin/env python3
"""
agent.py
========
A *smolagents* wrapper that lets an LLM answer the question

    What is the fluctuation of the credit spread in 2008 and 2009, in basis points?

The agent has access only to the abstractions that live in *tools_augmented.py*;
no direct SQL is possible.  The file fixes the JSON-serialisation crash that
occurred previously when we tried to dump the raw ``ChatMessage`` objects that
*smolagents* returns.

The fix: we serialise every message via ``str(message)`` so that the structure
is always JSON-encodable.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_credit_spread_snapshots_for_year,
    filter_parallel_eoy_snapshots,
    extract_single_sensitivity,
    calculate_percentage_change,
    average_vix_for_year,
    list_available_years,
)

###############################################################################
# Typed helper (for better json-schema generation)
###############################################################################

from typing import TypedDict, Union

class SnapshotDict(TypedDict):
    snapshot_date: str
    tenor_months: int
    sensitivity_musd: float

###############################################################################
# Tool wrappers exposed to the LLM
###############################################################################


@_tool
def list_credit_spread_snapshots_for_year_tool(year: int) -> List[SnapshotDict]:  # type: ignore[type-var]
    """Return **all** credit-spread sensitivity snapshots for *year*.

    Args:
        year (int): Calendar year (e.g. ``2008``).

    Returns:
        List[SnapshotDict]: Each dict has ``snapshot_date``, ``tenor_months``
        and ``sensitivity_musd`` keys.
    """
    return list_credit_spread_snapshots_for_year(year)  # type: ignore[return-value]


@_tool
def filter_parallel_eoy_snapshots_tool(snapshot_list: List[SnapshotDict]) -> List[SnapshotDict]:
    """Filter *snapshot_list* for rows that are **parallel-shift end-of-year**.

    Args:
        snapshot_list (List[SnapshotDict]): Raw snapshots.

    Returns:
        List[SnapshotDict]: Only rows with ``tenor_months == 0`` and
        ``snapshot_date`` ending in ``"-12-31"``.
    """
    return filter_parallel_eoy_snapshots(snapshot_list)  # type: ignore[arg-type]


@_tool
def extract_single_sensitivity_tool(snapshot_list: List[SnapshotDict]) -> float:
    """Extract the unique ``sensitivity_musd`` value from *snapshot_list*.

    Args:
        snapshot_list (List[SnapshotDict]): Must contain exactly *one* element.

    Returns:
        float: The sensitivity value in millions of USD.
    """
    return extract_single_sensitivity(snapshot_list)  # type: ignore[arg-type]


@_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value* rounded to
    one decimal place.
    """
    return calculate_percentage_change(old_value, new_value)


# ---------- Distraction / auxiliary tools -----------------------------------


@_tool
def average_vix_for_year_tool(year: int) -> float:
    """Return the average daily VIX close for *year* (irrelevant but exposed)."""
    return average_vix_for_year(year)


@_tool
def list_available_years_tool() -> List[int]:
    """List all calendar years for which any snapshot exists."""
    return list_available_years()

###############################################################################
# Builder – create ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_credit_spread_snapshots_for_year_tool,
        filter_parallel_eoy_snapshots_tool,
        extract_single_sensitivity_tool,
        calculate_percentage_change_tool,
        # distractions
        average_vix_for_year_tool,
        list_available_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent and store both the final answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose trace – convert non-serialisable objects to strings
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
