import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_ventures,
    list_dividend_years_for_venture,
    get_cash_dividend_payments,
    sum_values,
    calculate_percentage_growth,
    list_payment_types,   #  ⇢  distraction tool
    get_exchange_rate     #  ⇢  distraction tool
)

###############################################################################
# Wrap each domain helper with `@tool` so that the agent can invoke it.
###############################################################################

@_make_tool
def list_ventures_tool() -> List[str]:
    """Return every venture currently stored in the finance database.

    Returns:
        A list of venture names (strings) sorted alphabetically.
    """
    return list_ventures()


@_make_tool
def list_dividend_years_for_venture_tool(venture_name: str, payment_type: str = "cash") -> List[int]:
    """List fiscal years in which the venture issued the specified payment type.

    Args:
        venture_name: Exact name of the venture, e.g. "China Acetate Ventures".
        payment_type: Dividend payment type you are interested in (default "cash").

    Returns:
        A list of integer years (ascending order).  Empty list if none exist.
    """
    return list_dividend_years_for_venture(venture_name, payment_type)


@_make_tool
def get_cash_dividend_payments_tool(venture_name: str, year: int) -> List[float]:
    """Fetch *all* cash-dividend payments for a venture in a given fiscal year.

    Args:
        venture_name: Name of the venture whose payments to retrieve.
        year: Fiscal year of interest (e.g. 2010).

    Returns:
        A list of floats (millions of USD) representing each individual payment.
    """
    return get_cash_dividend_payments(venture_name, year)


@_make_tool
def sum_values_tool(numbers: List[float]) -> float:
    """Return the numeric sum of the provided list.

    Args:
        numbers: List of numeric values to add.

    Returns:
        The arithmetic total of the numbers as a float.
    """
    return sum_values(numbers)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage growth from an old value to a new value.

    Args:
        old_value: The earlier numeric value.
        new_value: The later numeric value.

    Returns:
        The growth expressed as a float percentage (e.g. 26.8).
    """
    return calculate_percentage_growth(old_value, new_value)

###############################################################################
# Distraction / supplementary tools – NOT required for the optimal solution
###############################################################################

@_make_tool
def list_payment_types_tool(venture_name: str, year: int) -> List[str]:
    """(Decoy) Return all distinct dividend payment types for a venture & year.

    Args:
        venture_name: Name of the venture.
        year: Fiscal year.

    Returns:
        A list of strings such as ["cash", "stock"].
    """
    # Convert the set returned by the underlying helper into a list for JSON-ability
    return sorted(list_payment_types(venture_name, year))


@_make_tool
def get_exchange_rate_tool(year: int, currency: str) -> float:
    """(Decoy) Retrieve the USD exchange-rate for a currency in a given year.

    Args:
        year: Fiscal year.
        currency: ISO currency code (e.g. "EUR").

    Returns:
        Exchange rate expressed as float USD per one unit of the currency.
    """
    return get_exchange_rate(year, currency)

###############################################################################
# Utility – create a ToolCallingAgent bound to all wrappers above
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objs = [
        list_ventures_tool,
        list_dividend_years_for_venture_tool,
        get_cash_dividend_payments_tool,
        sum_values_tool,
        calculate_percentage_growth_tool,
        list_payment_types_tool,  #  distraction
        get_exchange_rate_tool    #  distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point (as required by the environment spec)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial Q&A agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the OpenAI backend.")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning & tool-call trace.")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    reasoning_dump = {
        "final_output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(reasoning_dump, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
