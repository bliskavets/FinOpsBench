from __future__ import annotations

"""
agent.py (patched)
------------------
A *smolagents* Tool-Calling agent wired to the domain-specific helpers defined
in ``tools_augmented.py``.  The previous version failed because some of the
wrapped tool functions lacked complete **docstrings** describing *all*
arguments, which the `smolagents` JSON-schema generator requires.  This file
adds the missing parameter documentation so that the schema can be derived
successfully at runtime.
"""

import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool  # decorator to register a function as a tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_events,
    get_event_id_by_name,
    list_adjustment_categories,
    get_category_id,
    get_adjustment_amount_for_event,
    list_adjustments_for_event,
    absolute_value,
    calculate_percentage,
    fetch_currency_full_name,
)

# ---------------------------------------------------------------------------
# Wrap each helper function with @tool and **full type-hints & docstrings**
# ---------------------------------------------------------------------------


@_tool
def list_events_tool() -> List[str]:
    """Return the names of all accounting events stored in the finance DB."""

    return list_events()


@_tool
def get_event_id_by_name_tool(event_name: str) -> Optional[int]:
    """Convert an event’s human-readable *name* to its internal numeric ID.

    Args:
        event_name: Exact event name as returned by :pyfunc:`list_events_tool`.

    Returns
    -------
    Optional[int]
        The internal ID for *event_name* if it exists, otherwise ``None``.
    """

    return get_event_id_by_name(event_name)


@_tool
def list_adjustment_categories_tool() -> List[str]:
    """List all adjustment category labels (e.g. ``"gross"``, ``"tax"``)."""

    return list_adjustment_categories()


@_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Translate a category label into its internal ID.

    Args:
        category_name: Adjustment category label – for example ``"gross"`` or
            ``"tax"``.

    Returns
    -------
    Optional[int]
        The database ID associated with *category_name* or ``None`` if the
        category does not exist.
    """

    return get_category_id(category_name)


@_tool
def get_adjustment_amount_for_event_tool(
    event_id: int,
    category_id: int,
    currency: str = "USD",
) -> float:
    """Retrieve the adjustment amount for a given *(event, category, currency)*.

    Args:
        event_id: Numeric ID of the accounting event.
        category_id: Numeric ID of the adjustment category.
        currency: 3-letter ISO currency code (default "USD").

    Returns
    -------
    float
        The first matching adjustment amount stored in the database.
    """

    return get_adjustment_amount_for_event(event_id, category_id, currency=currency)


@_tool
def list_adjustments_for_event_tool(event_name: str) -> List[Tuple[str, float]]:
    """Return ``(category_name, amount)`` pairs for *event_name* in USD.

    Args:
        event_name: Human-readable event name.

    Returns
    -------
    list[tuple[str, float]]
        A list of ``(category_name, amount)`` tuples for the specified event.
    """

    return list_adjustments_for_event(event_name)


@_tool
def absolute_value_tool(number: float) -> float:
    """Return the absolute (non-negative) value of *number*.

    Args:
        number: Any real number.

    Returns
    -------
    float
        ``abs(number)`` – the magnitude of the supplied value.
    """

    return absolute_value(number)


@_tool
def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 1) -> str:
    """Compute *numerator / denominator × 100* and format as a percentage.

    Args:
        numerator: The part value.
        denominator: The whole value; must be non-zero.
        rounding: Number of decimal places (default 1).

    Returns
    -------
    str
        Percentage string such as ``"12.7%"``.
    """

    return calculate_percentage(numerator, denominator, rounding=rounding)


@_tool
def fetch_currency_full_name_tool(code: str) -> Optional[str]:
    """Return the full ISO-4217 currency name for *code* (mostly distraction).

    Args:
        code: 3-letter ISO currency code (e.g. ``"USD"``).

    Returns
    -------
    Optional[str]
        The currency's full name, or ``None`` if *code* is not recognised.
    """

    return fetch_currency_full_name(code)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired to our domain tools."""

    tools = [
        list_events_tool,
        get_event_id_by_name_tool,
        list_adjustment_categories_tool,
        get_category_id_tool,
        get_adjustment_amount_for_event_tool,
        list_adjustments_for_event_tool,
        absolute_value_tool,
        calculate_percentage_tool,
        fetch_currency_full_name_tool,  # distraction but exposed
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the financial-analysis agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's detailed output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (OpenAI compatible)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()
