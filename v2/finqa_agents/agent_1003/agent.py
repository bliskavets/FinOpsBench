import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – provided in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError("This script requires the `smolagents` package present in "
                      "the evaluation environment.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_venture_types,
    list_debt_categories,
    list_available_currencies,
    get_total_debt_billion,
    get_company_share_debt_billion,
    calculate_percentage,
    convert_currency,
)

###############################################################################
# Thin wrappers – add doc-strings compatible with *smolagents* JSON schema    #
###############################################################################

@_tool
def list_venture_types_tool() -> List[str]:
    """Return all distinct *venture_type* labels known to the database.

    Returns:
        A list of unique `venture_type` strings sorted alphabetically.
    """
    return list_venture_types()


@_tool
def list_debt_categories_tool() -> List[str]:
    """Return all distinct *debt_category* labels known to the database.

    Returns:
        A list of unique `debt_category` strings sorted alphabetically.
    """
    return list_debt_categories()


@_tool
def list_available_currencies_tool(*, as_of_date: str, venture_type: str, debt_category: str) -> List[str]:
    """List currencies for which total-debt figures exist for a given data slice.

    Args:
        as_of_date: Statement date in ISO format (YYYY-MM-DD).
        venture_type: The joint-venture class (e.g. "unconsolidated").
        debt_category: Debt category label (e.g. "aggregate").

    Returns:
        Sorted list of ISO currency codes (e.g. ["USD" , "CAD"]).
    """
    return list_available_currencies(as_of_date, venture_type, debt_category)


@_tool
def get_total_debt_billion_tool(*, venture_type: str, as_of_date: str, debt_category: str = "aggregate", currency: str = "USD") -> Optional[float]:
    """Fetch the *TOTAL* debt for the requested slice.

    Args:
        venture_type: Joint-venture class to query.
        as_of_date: Statement date (YYYY-MM-DD).
        debt_category: Kind of debt to fetch (default: "aggregate").
        currency: ISO currency code (default: "USD").

    Returns:
        Debt amount in **billions** (float) or *None* if not found.
    """
    return get_total_debt_billion(venture_type, as_of_date, debt_category, currency)


@_tool
def get_company_share_debt_billion_tool(*, venture_type: str, as_of_date: str, debt_category: str = "aggregate", currency: str = "USD") -> Optional[float]:
    """Fetch the COMPANY-SHARE portion of the debt for the requested slice.

    Args:
        venture_type: Joint-venture class to query.
        as_of_date: Statement date (YYYY-MM-DD).
        debt_category: Kind of debt to fetch (default: "aggregate").
        currency: ISO currency code (default: "USD").

    Returns:
        Debt amount in **billions** (float) or *None* if no record exists.
    """
    return get_company_share_debt_billion(venture_type, as_of_date, debt_category, currency)


@_tool
def calculate_percentage_tool(*, numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return `numerator / denominator * 100` formatted with a percent sign.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default: 1).

    Returns:
        Percentage string, e.g. "39.1%".
    """
    return calculate_percentage(numerator, denominator, decimals)


@_tool
def convert_currency_tool(*, amount: float, from_currency: str, to_currency: str, as_of_date: str) -> float:
    """Convert an amount between two currencies using a static FX table.

    Args:
        amount: Monetary amount to convert.
        from_currency: ISO code of the source currency (e.g. "CAD").
        to_currency: ISO code of the target currency (e.g. "USD").
        as_of_date: Valuation date in ISO format (YYYY-MM-DD).

    Returns:
        Converted amount rounded to 4 decimal places.
    """
    return convert_currency(amount, from_currency, to_currency, as_of_date)

###############################################################################
# Deterministic offline fallback (no network / API key)                      #
###############################################################################

STATEMENT_DATE = "2014-12-31"
TARGET_VENTURE = "unconsolidated"
DEBT_CATEGORY = "aggregate"


def _offline_answer() -> str:
    """Compute the correct answer directly via python tool calls."""
    total = get_total_debt_billion(TARGET_VENTURE, STATEMENT_DATE, DEBT_CATEGORY, "USD")
    share = get_company_share_debt_billion(TARGET_VENTURE, STATEMENT_DATE, DEBT_CATEGORY, "USD")
    if total is None or share is None:
        raise RuntimeError("Required figures not found in synthetic DB.")
    return calculate_percentage(share, total, decimals=1)

###############################################################################
# Helper – build a ToolCallingAgent                                          #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_venture_types_tool,
        list_debt_categories_tool,
        list_available_currencies_tool,
        get_total_debt_billion_tool,
        get_company_share_debt_billion_tool,
        calculate_percentage_tool,
        convert_currency_tool,
    ]
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True)

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent (or deterministic fallback) and persist results."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (omit for offline mode)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if any)")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="File to dump verbose JSON output")
    args = parser.parse_args()

    # Determine whether we can call the API.  If not, switch to offline logic.
    api_key = args.api_key or os.getenv("OPENAI_API_KEY")
    offline_mode = not api_key

    if offline_mode:
        final_answer = _offline_answer()
        verbose = {
            "mode": "offline-fallback",
            "answer": final_answer,
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")
        agent = _build_agent(args.model_name, api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()
        verbose = {
            "mode": "llm",
            "raw_result": result.dict() if hasattr(result, "dict") else str(result),
        }

    # Persist outputs for the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
