#!/usr/bin/env python3
"""
agent.py

A minimal smolagents powered tool-calling agent for the synthetic
finance environment.  The previous revision failed because the tool
wrappers' docstrings were not formatted in a way that *smolagents* (via
`docstring_parser`) could extract argument descriptions.  This version
uses a standard Google/Numpy-style docstring with an explicit "Args:" /
"Returns:" section for **every** parameter so that JSON-schema
extraction succeeds.

Example usage (exactly as required by the task spec):

    python agent.py \
        --system_prompt_file agent_system_prompt.txt \
        --model_name gpt-3.5-turbo-0613 \
        --api_key $OPENAI_API_KEY \
        --api_base https://api.openai.com/v1 \
        --output agent_answer.txt \
        --output_verbose agent_verbose.json
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – present in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Import domain-specific logic
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
# Tool wrappers – each has a proper docstring so smolagents can parse it.    #
###############################################################################

@_make_tool
def list_financial_statement_types_tool(year: int) -> List[str]:
    """List statement types (e.g. Balance Sheet, Income Statement) for a year.

    Args:
        year (int): Fiscal year, e.g. ``2004``.

    Returns:
        List[str]: All distinct statement types available for *year*.
    """
    return _t.list_financial_statement_types(year)


@_make_tool
def get_statement_id_tool(year: int, statement_type: str) -> int:
    """Get the primary-key identifier of a financial statement.

    Args:
        year (int): Fiscal year of the statement, e.g. ``2004``.
        statement_type (str): Statement category, e.g. ``"Balance Sheet"``.

    Returns:
        int: Internal id that uniquely identifies the requested statement.
    """
    return _t.get_statement_id(year, statement_type)


@_make_tool
def list_line_items_tool(fs_id: int) -> List[str]:
    """List all line-item names contained in a statement.

    Args:
        fs_id (int): Identifier obtained from ``get_statement_id_tool``.

    Returns:
        List[str]: Names of every line item in the statement.
    """
    return _t.list_line_items(fs_id)


@_make_tool
def fetch_line_item_amount_tool(fs_id: int, line_item: str) -> float:
    """Fetch the USD amount for *line_item* inside the given statement.

    Args:
        fs_id (int): Statement identifier.
        line_item (str): Exact line-item name to query.

    Returns:
        float: Numerical amount in USD (millions).
    """
    return _t.fetch_line_item_amount(fs_id, line_item)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting amount (denominator).
        new_value (float): Amount to compare against *old_value*.

    Returns:
        str: Percentage change rounded to the nearest whole percent and
            formatted with a sign (e.g. "-24%", "+7%", "0%").
    """
    return _t.calculate_percentage_change(old_value, new_value)


# ————————————————— Distractor helpers (not needed for correct answer) ————
@_make_tool
def get_total_assets_tool(year: int) -> float:
    """Return *Total Assets* for the given fiscal year (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Total assets amount in USD (millions).
    """
    return _t.get_total_assets(year)


@_make_tool
def get_revenue_tool(year: int) -> float:
    """Return *Revenue* for the given fiscal year (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Revenue amount in USD (millions).
    """
    return _t.get_revenue(year)


###############################################################################
# Agent factory
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401 – imperative mood
    """Create and configure a ToolCallingAgent.

    Args:
        model_name (str): OpenAI model id, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (str | None): OpenAI API key or ``None`` to rely on env var.
        api_base (str | None): Optional non-default base URL for the API.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    tool_objects: List[Tool] = [
        list_financial_statement_types_tool,
        get_statement_id_tool,
        list_line_items_tool,
        fetch_line_item_amount_tool,
        calculate_percentage_change_tool,
        get_total_assets_tool,   # distractor
        get_revenue_tool,        # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # generous but bounded
        verbosity_level=20,    # capture reasoning trace
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text).")
    parser.add_argument("--output_verbose", required=True, help="Where to write the JSON reasoning / tool-call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key (if not via env var).")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Any = {
        "answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
