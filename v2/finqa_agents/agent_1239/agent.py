"""agent.py

A *smolagents* Tool-Calling agent wired to the augmented synthetic
financial database.  The agent receives a natural-language **system
prompt**, can call the available tools, and must ultimately emit ONLY the
final answer string (e.g. "8.1%").

The previous version crashed because smolagents could not generate a JSON
schema for some tool wrappers – their doc-strings lacked **Args** / **Returns**
sections describing the function parameters.  This file fixes that issue by
adding properly-structured doc-strings to *all* tool wrapper functions.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency guard – import *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluated environment expected to have it
    raise SystemExit(
        "The 'smolagents' package is required to run agent.py – install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import the functions exposed by tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – after smolagents guard
    list_all_indices,
    search_indices,
    get_index_id,
    get_index_cumulative_value_by_id,
    compute_percentage_change,
    format_as_percentage,
    get_random_market_quote,  # distraction tool
)

# ---------------------------------------------------------------------------
# Tool wrappers – each one must have a doc-string with Args / Returns so that
# `smolagents` can build its JSON schema automatically.
# ---------------------------------------------------------------------------


@make_tool
def list_all_indices_tool() -> List[str]:
    """Return the names of **all** stock-market indices stored in the database.

    Returns:
        A list with every index name (strings) sorted alphabetically.
    """

    return list_all_indices()


@make_tool
def search_indices_tool(keyword: str) -> List[str]:
    """Search for indices whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside index names.  The search is
                  case-insensitive and wild-carded (equivalent to SQL LIKE
                  "%keyword%").
    Returns:
        A list of matching index names.  Empty list if no match.
    """

    return search_indices(keyword)


@make_tool
def get_index_id_tool(index_name: str) -> int:
    """Translate a textual *index_name* into its internal numeric identifier.

    Args:
        index_name: Exact name of the index (e.g. "s&p 500 index").
    Returns:
        Integer *index_id* that can be used with other tools operating on IDs.
    """

    return get_index_id(index_name)


@make_tool
def get_index_cumulative_value_by_id_tool(index_id: int, date_iso: str) -> float:
    """Retrieve the cumulative value for (*index_id*, *date_iso*).

    Args:
        index_id: Numeric identifier obtained via `get_index_id`.
        date_iso: Date in ISO format YYYY-MM-DD.
    Returns:
        Floating-point cumulative value for the specified date.
    """

    return get_index_cumulative_value_by_id(index_id, date_iso)


@make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute percentage change between two values.

    Args:
        start_value: Initial value.
        end_value:   Value at the end of the period.
    Returns:
        Percentage change expressed as a float (e.g. 8.1 for 8.1%).
    """

    return compute_percentage_change(start_value, end_value)


@make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* into a human-readable percentage string.

    Args:
        value:     Numeric value to format (e.g. 8.094).
        decimals:  Number of decimal places to round to (default: 1).
    Returns:
        A string like "8.1%".
    """

    return format_as_percentage(value, decimals)


@make_tool
def get_random_market_quote_tool(index_name: str) -> float:
    """Return a random, irrelevant market quote (distraction tool).

    Args:
        index_name: Name of the index for which to generate a random quote.
    Returns:
        Random floating-point number between ~80 and 220.
    """

    return get_random_market_quote(index_name)


# ---------------------------------------------------------------------------
# Build a ToolCallingAgent wired to the tools defined above
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and configure a *ToolCallingAgent*.

    Args:
        model_name: OpenAI / compatible chat-model name (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (optional – env var fallback).
        api_base:   Alternative base URL for the API (optional).
    Returns:
        A configured `ToolCallingAgent` ready to `.run(system_prompt)`.
    """

    # All wrapper functions decorated with @make_tool automatically become
    # instances of *smolagents.Tool*.  Collect them explicitly so that we can
    # supply the list to the agent constructor.
    tool_objects: List[Tool] = [
        list_all_indices_tool,
        search_indices_tool,
        get_index_id_tool,
        get_index_cumulative_value_by_id_tool,
        compute_percentage_change_tool,
        format_as_percentage_tool,
        get_random_market_quote_tool,  # intentional distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,            # sufficient for multi-hop reasoning
        verbosity_level=20,      # capture detailed trace for debugging
        return_full_result=True, # we want messages + final answer
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – orchestrate the agent execution and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple procedural entry point
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent on the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key – defaults to env var")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent: ToolCallingAgent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
