"""
agent.py
========
A *fixed* version of the agent wrapper that relies on **smolagents**.  The only
change versus the previous incarnation is that every function decorated with
`@tool` now contains a fully-fledged Google-style docstring, including explicit
`Args:` / `Returns:` sections.  This is required because *smolagents* parses
those docstrings to build an OpenAI-function-calling JSON schema.  Failing to
provide argument descriptions causes a `DocstringParsingException`.

The functional behaviour (tools wired, CLI interface, etc.) is unchanged.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency expected inside the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers (from our *augmented* tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_financial_item_id,
    get_yearly_amount_thousands,
    convert_units,
    get_amortisation_schedule_id,
    get_amortisation_expense_millions,
    add_numbers,
    list_financial_items,
    list_amortisation_schedules,
)

# ---------------------------------------------------------------------------
# Wrapper functions – every one receives an adequate Google-style docstring.
# ---------------------------------------------------------------------------

@make_tool
def get_financial_item_id_tool(item_name: str) -> int:
    """Return the surrogate identifier for a named financial statement item.

    Args:
        item_name: Human-readable name of the item, e.g. "Accumulated Amortisation".

    Returns:
        The integer *item_id* that the database uses internally.
    """
    return get_financial_item_id(item_name)


@make_tool
def get_yearly_amount_thousands_tool(year: int, item_id: int) -> int:
    """Retrieve the monetary amount for *(year, item)* in **thousands** of USD.

    Args:
        year: Fiscal year of interest (e.g. 2005).
        item_id: Identifier obtained via `get_financial_item_id_tool`.

    Returns:
        Amount expressed in thousands of dollars.
    """
    return get_yearly_amount_thousands(year=year, item_id=item_id)


@make_tool
def convert_units_tool(
    amount: float,
    from_unit: str,
    to_unit: str,
    rounding: Optional[int] = 1,
) -> float:
    """Convert a monetary *amount* between supported units.

    Args:
        amount: Numeric value to convert.
        from_unit: Unit of the input value ("thousands" or "millions").
        to_unit: Desired output unit ("thousands" or "millions").
        rounding: Number of decimal places for rounding; set to *None* to skip.

    Returns:
        The converted amount, rounded per the `rounding` parameter.
    """
    return convert_units(amount, from_unit=from_unit, to_unit=to_unit, rounding=rounding)


@make_tool
def get_amortisation_schedule_id_tool(description: str) -> int:
    """Return the identifier of a named amortisation schedule.

    Args:
        description: Textual description of the schedule, e.g.
            "Intangible Assets Amortisation Forecast".

    Returns:
        The integer *schedule_id*.
    """
    return get_amortisation_schedule_id(description)


@make_tool
def get_amortisation_expense_millions_tool(schedule_id: int, year: int) -> float:
    """Fetch forecast amortisation expense for a given schedule and year.

    Args:
        schedule_id: Identifier obtained via `get_amortisation_schedule_id_tool`.
        year: Fiscal year (e.g. 2006).

    Returns:
        Expense expressed in **millions** of USD.
    """
    return get_amortisation_expense_millions(schedule_id=schedule_id, year=year)


@make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        The value *a + b*.
    """
    return add_numbers(a, b)


# Distractor tools (not required for the optimal solution) ------------------

@make_tool
def list_financial_items_tool() -> List[str]:
    """List every financial item name present in the database.

    Returns:
        A list of item names sorted alphabetically.
    """
    return list_financial_items()


@make_tool
def list_amortisation_schedules_tool() -> List[str]:
    """Return descriptions of all amortisation schedules in the database.

    Returns:
        A list of schedule descriptions sorted alphabetically.
    """
    return list_amortisation_schedules()


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent -------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: Optional API key (read from env if *None*).
        api_base: Optional non-default base URL.

    Returns:
        Configured `ToolCallingAgent` instance.
    """
    tool_objects = [
        get_financial_item_id_tool,
        get_yearly_amount_thousands_tool,
        convert_units_tool,
        get_amortisation_schedule_id_tool,
        get_amortisation_expense_millions_tool,
        add_numbers_tool,
        list_financial_items_tool,
        list_amortisation_schedules_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # ensure full trace is captured
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Parse CLI args, run the agent and persist outputs (plain + verbose)."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Save outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
