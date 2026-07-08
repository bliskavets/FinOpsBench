import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories_for_year,
    list_components,
    get_component_amount,
    get_year_total_reorg_amount,
    compute_percentage,
    get_interest_expense,
    list_currencies_for_year,
    get_average_fx_rate,
)

###############################################################################
# Tool wrappers – expose Python helpers to the LLM via *smolagents*
###############################################################################

@_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return all reorganisation *category* names that have data for a year.

    Args:
        year: Fiscal year to inspect (e.g., 2013).

    Returns:
        A list with the distinct category names (sorted).
    """
    return list_categories_for_year(year)


@_tool
def list_components_tool(category_name: str, year: int) -> List[str]:
    """List component names found inside a category for a given year.

    Args:
        category_name: Exact category name as stored in the DB.
        year: Fiscal year (e.g., 2013).

    Returns:
        A list of component names (sorted).
    """
    return list_components(category_name, year)


@_tool
def get_component_amount_tool(category_name: str, component_name: str, year: int) -> Optional[float]:
    """Get the monetary amount for a single component.

    Args:
        category_name: Category that the component belongs to.
        component_name: Component whose amount we want.
        year: Fiscal year.

    Returns:
        The amount expressed in millions of USD, or **None** if not found.
    """
    return get_component_amount(category_name, component_name, year)


@_tool
def get_year_total_reorg_amount_tool(year: int) -> Optional[float]:
    """Return the grand-total of all reorganisation items for a year.

    Args:
        year: Fiscal year (e.g., 2013).

    Returns:
        Grand-total amount (USD millions) or **None** if unavailable.
    """
    return get_year_total_reorg_amount(year)


@_tool
def compute_percentage_tool(part: float, whole: float, digits: int = 1) -> str:
    """Compute *part / whole* as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        digits: Number of decimal places to keep (default **1**).

    Returns:
        Percentage formatted as a string, e.g. "65.3%".
    """
    return compute_percentage(part, whole, digits)

###############################################################################
# Decoy / noise tools – not required for the optimal reasoning chain
###############################################################################

@_tool
def get_interest_expense_tool(year: int) -> Optional[float]:
    """Return net interest expense for the year (noise tool).

    Args:
        year: Fiscal year.

    Returns:
        Net interest expense (USD millions) or **None** if missing.
    """
    return get_interest_expense(year)


@_tool
def list_currencies_for_year_tool(year: int) -> List[str]:
    """List ISO currency codes that have an average FX rate recorded (noise).

    Args:
        year: Fiscal year.

    Returns:
        A list of ISO currency codes.
    """
    return list_currencies_for_year(year)


@_tool
def get_average_fx_rate_tool(year: int, currency: str) -> Optional[float]:
    """Return the average FX rate for a currency in a year (noise).

    Args:
        year: Fiscal year.
        currency: ISO currency code (e.g., "BRL").

    Returns:
        Average FX rate or **None** if not present.
    """
    return get_average_fx_rate(year, currency)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our finance-analysis tools."""

    tool_objects = [
        list_categories_for_year_tool,
        list_components_tool,
        get_component_amount_tool,
        get_year_total_reorg_amount_tool,
        compute_percentage_tool,
        # Decoys
        get_interest_expense_tool,
        list_currencies_for_year_tool,
        get_average_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="Provider API key")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    _cli()
