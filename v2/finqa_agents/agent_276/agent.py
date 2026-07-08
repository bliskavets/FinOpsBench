import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.tools import tool as _make_tool  # decorator that extracts
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – eval infra must provide it
    raise SystemExit(
        "The 'smolagents' package is required to run agent.py.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after dependency check
    list_available_years,
    list_expense_categories_for_year,
    get_category_amount,
    get_category_percent_of_total,
    compute_total_from_amount_and_percent,
    get_fuel_consumption_stats,
    list_top_expense_categories_by_amount,
    get_total_expenses_via_sum,
)

# ---------------------------------------------------------------------------
# smolagents Tool wrappers – every docstring **must** follow Google style so
# that smolagents can auto-generate a JSON schema from it.
# ---------------------------------------------------------------------------
@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Returns:
        A list of years (ascending), e.g. ``[2014, 2015, 2016, 2017, 2018]``.
    """
    return list_available_years()


@_make_tool
def list_expense_categories_for_year_tool(year: int) -> List[str]:
    """Get the operating-expense categories recorded for a year.

    Args:
        year: The fiscal year whose categories should be fetched (e.g. ``2018``).

    Returns:
        A list like ``["Fuel", "Labor", "Maintenance", ...]``.
    """
    return list_expense_categories_for_year(year)


@_make_tool
def get_category_amount_tool(year: int, category: str) -> float:
    """Return the dollar amount (millions) spent on *category* in *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2018``).
        category: Expense category name, case-insensitive (e.g. ``"Fuel"``).

    Returns:
        Amount in **millions** of USD.
    """
    return float(get_category_amount(year, category))


@_make_tool
def get_category_percent_of_total_tool(year: int, category: str) -> float:
    """Return what percentage of total OPEX the category represents.

    Args:
        year: Fiscal year (e.g. ``2018``).
        category: Expense category (e.g. ``"Fuel"``).

    Returns:
        Percentage value such as ``23.6`` for 23.6 %.
    """
    return float(get_category_percent_of_total(year, category))


@_make_tool
def compute_total_from_amount_and_percent_tool(amount_millions: float, percent_of_total: float) -> float:
    """Compute total operating expenses from a category's amount & share.

    Args:
        amount_millions: Dollar amount (in millions) of the category.
        percent_of_total: Share of that category in percent (e.g. ``23.6``).

    Returns:
        Total operating expenses in millions of USD.
    """
    return compute_total_from_amount_and_percent(amount_millions, percent_of_total)


# -----------------------  supplementary / distracting tools  ----------------
@_make_tool
def get_fuel_consumption_stats_tool(year: int) -> Dict[str, float]:
    """Return physical fuel-consumption statistics for a year.

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        Dict with keys ``gallons`` (int) and ``avg_price_per_gallon`` (float).
    """
    gallons, price = get_fuel_consumption_stats(year)
    return {"gallons": gallons, "avg_price_per_gallon": price}


@_make_tool
def list_top_expense_categories_by_amount_tool(year: int, top_n: int = 3) -> List[Dict[str, float]]:
    """Return the *top_n* expense categories by absolute amount for a year.

    Args:
        year: Fiscal year.
        top_n: Number of categories to return, defaults to 3.

    Returns:
        List of dicts with keys ``category`` and ``amount_millions``.
    """
    rows = list_top_expense_categories_by_amount(year, top_n)
    return [{"category": cat, "amount_millions": amt} for cat, amt in rows]


@_make_tool
def get_total_expenses_via_sum_tool(year: int) -> float:
    """Return the sum of all category amounts for *year* (millions USD).

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        Total operating expenses in millions.
    """
    return get_total_expenses_via_sum(year)


# Bundle tools for registration with the agent
TOOLS: List[Tool] = [
    list_available_years_tool,
    list_expense_categories_for_year_tool,
    get_category_amount_tool,
    get_category_percent_of_total_tool,
    compute_total_from_amount_and_percent_tool,
    get_fuel_consumption_stats_tool,
    list_top_expense_categories_by_amount_tool,
    get_total_expenses_via_sum_tool,
]


# ---------------------------------------------------------------------------
# Helper – instantiate the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our finance tools.

    Args:
        model_name: OpenAI-compatible chat model ID (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model backend.
        api_base: Optional custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM tool-calling agent and store the answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the airline-expenses QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer (plain text).")
    parser.add_argument("--output_verbose", required=True, help="File to store verbose JSON trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="API key for the model backend.")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    verbose_payload: Dict[str, object] = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],  # ensure serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()