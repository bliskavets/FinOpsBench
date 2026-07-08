#!/usr/bin/env python
"""
agent.py — fixed version

This file replaces the previous (failing) implementation.  The only
problem reported was that *smolagents* could not auto-generate JSON
schemas for the tool wrappers because the docstrings were missing **Args**
/ **Returns** sections.  The wrappers below now follow the exact same
pattern used in the reference file that worked (the so-called
"additional agent file content").

No functional logic has changed – we simply provide fully-fledged
Google-style docstrings so that `smolagents.tools.tool` can parse them
successfully.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – required at runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_rsu_position_ids_by_date,
    get_units_for_position,
    get_position_meta,
    get_valuation_ids_for_position,
    get_valuation_details,
    get_latest_usd_valuation_for_position,
    list_all_rsu_types,
    get_average_fair_value_by_type,
)

###############################################################################
# Tool wrappers – every wrapper supplies a full Google-style docstring so that
# smolagents can derive a JSON schema without raising DocstringParsingException
###############################################################################

@make_tool
def get_rsu_position_ids_by_date_tool(date_iso: str) -> List[int]:
    """Return IDs of all RSU positions outstanding on *date_iso*.

    Args:
        date_iso: Date in ISO-8601 format (e.g. "2010-10-30").

    Returns:
        A list of integer *position_id* values for RSU positions that are
        outstanding on the specified date.
    """
    return get_rsu_position_ids_by_date(date_iso)


@make_tool
def get_units_for_position_tool(position_id: int) -> Optional[int]:
    """Return the number of RSUs linked to *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        The count of RSUs for the given position, or *None* if the position
        cannot be found.
    """
    return get_units_for_position(position_id)


@make_tool
def get_position_meta_tool(position_id: int) -> Optional[Dict[str, str]]:
    """Return meta-data for a position.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        A dictionary with keys ``description``, ``as_of_date`` and
        ``rsu_type`` describing the position, or *None* if it does not
        exist.
    """
    return get_position_meta(position_id)


@make_tool
def get_valuation_ids_for_position_tool(position_id: int) -> List[int]:
    """List every *valuation_id* associated with *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        A list of integer valuation IDs linked to the position.
    """
    return get_valuation_ids_for_position(position_id)


@make_tool
def get_valuation_details_tool(valuation_id: int) -> Optional[Dict[str, Any]]:
    """Return details for a valuation entry.

    Args:
        valuation_id: Identifier of the valuation record.

    Returns:
        A dictionary with keys ``rsu_type``, ``valuation_date``,
        ``fair_value_per_share`` and ``currency``; or *None* if the record
        does not exist.
    """
    return get_valuation_details(valuation_id)


@make_tool
def get_latest_usd_valuation_for_position_tool(position_id: int) -> Optional[float]:
    """Return the latest USD fair-value-per-share for *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        The most recent USD-denominated fair value per share, or *None* if
        no USD valuation exists.
    """
    return get_latest_usd_valuation_for_position(position_id)

# ---------------------------------------------------------------------------
# Supplementary / distraction wrappers (unchanged logic, fixed docstrings)
# ---------------------------------------------------------------------------

@make_tool
def list_all_rsu_types_tool() -> List[str]:
    """Return all distinct ``rsu_type`` values present in the dataset.

    Returns:
        A list of RSU type strings (e.g., ["standard", "performance" …]).
    """
    return list_all_rsu_types()


@make_tool
def get_average_fair_value_by_type_tool(rsu_type: str) -> Optional[float]:
    """Return the mean USD fair value per share for *rsu_type*.

    Args:
        rsu_type: RSU classification, e.g. "standard".

    Returns:
        The average USD fair-value-per-share for the given type, or *None*
        if no USD valuations exist.
    """
    return get_average_fair_value_by_type(rsu_type)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: OpenAI chat model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key (can be *None* if provided via env var).
        api_base:   Optional alternative base URL for the OpenAI endpoint.

    Returns:
        A configured ToolCallingAgent ready for use.
    """
    tools = [
        get_rsu_position_ids_by_date_tool,
        get_units_for_position_tool,
        get_position_meta_tool,
        get_valuation_ids_for_position_tool,
        get_valuation_details_tool,
        get_latest_usd_valuation_for_position_tool,
        list_all_rsu_types_tool,
        get_average_fair_value_by_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning & tool calls in verbose JSON
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the RSU valuation agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
