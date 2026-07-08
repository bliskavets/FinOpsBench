import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to be present in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_amount_for_item_year,
    get_total_cash_collateral,
    list_items_by_category,
    add_two_numbers,
    add_list,
    calculate_percentage,
    get_total_income_statement,  # distraction tool
)

# ---------------------------------------------------------------------------
# Wrap each raw Python function into a *smolagents* Tool with a fully-
# specified docstring so the JSON schema generation succeeds.
# ---------------------------------------------------------------------------


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int = 2010) -> float:
    """Return the amount (in millions of USD) for a given balance-sheet item.

    Args:
        item_name: Name of the item to look up (e.g. "cash performance bonds").
        year: Calendar year for which the amount is requested. Defaults to 2010.

    Returns:
        The amount expressed in millions of USD.
    """
    return get_amount_for_item_year(item_name, year)


@_make_tool
def get_total_cash_collateral_tool(year: int = 2010) -> float:
    """Return the total cash-collateral amount for a specific year.

    Args:
        year: Calendar year. Defaults to 2010.

    Returns:
        The pre-computed total of all cash-collateral components (millions USD).
    """
    return get_total_cash_collateral(year)


@_make_tool
def list_items_by_category_tool(category: str, year: int = 2010) -> dict:
    """List every item in a category together with its amount.

    Args:
        category: The category to query (e.g. "collateral_component").
        year: Calendar year. Defaults to 2010.

    Returns:
        A mapping ``{item_name: amount_in_millions}``.
    """
    return list_items_by_category(category, year)


@_make_tool
def add_two_numbers_tool(value1: float, value2: float) -> float:
    """Add two numbers and return the sum.

    Args:
        value1: First numeric operand.
        value2: Second numeric operand.

    Returns:
        The sum ``value1 + value2``.
    """
    return add_two_numbers(value1, value2)


@_make_tool
def add_list_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values.

    Returns:
        The sum of *values*.
    """
    return add_list(values)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute ``numerator / denominator * 100`` formatted as a string.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction.
        decimals: Number of digits after the decimal point in the output. Defaults to 1.

    Returns:
        Percentage string with a trailing percent sign (e.g. "97.7%").
    """
    return calculate_percentage(numerator, denominator, decimals)


# A distraction / decoy tool – not required for the optimal solution.
@_make_tool
def get_total_income_statement_tool(year: int = 2010) -> float:
    """Return the aggregate amount of income-statement items (irrelevant).

    Args:
        year: Calendar year. Defaults to 2010.

    Returns:
        Total income-statement amount (millions USD) for the year.
    """
    return get_total_income_statement(year)


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired up with the above tools.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Underlying chat-model identifier.
        api_key: OpenAI API key (if required by backend).
        api_base: Alternate API base URL (optional).

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        get_amount_for_item_year_tool,
        get_total_cash_collateral_tool,
        list_items_by_category_tool,
        add_two_numbers_tool,
        add_list_tool,
        calculate_percentage_tool,
        get_total_income_statement_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call trace",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model identifier",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
