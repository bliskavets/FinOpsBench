import argparse
import json
import os
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# Third-party – smolagents framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in the evaluation image
    raise ImportError(
        "The 'smolagents' package is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – imported from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_issuers,
    get_issuer_id_by_name,
    list_repurchase_periods_for_issuer_and_year,
    filter_period_ids_starting_on_or_after,
    get_total_shares_in_period,
    get_yearly_total_shares_for_issuer,
    compute_percentage,
    # ------------- distractions
    get_daily_close_price,
    list_exchange_rates,
    list_equity_comp_transactions_for_employee,
)

###############################################################################
# 1️⃣  Thin wrappers that expose each function to the LLM through smolagents  #
###############################################################################


@_make_tool
def list_all_issuers_tool() -> List[Dict[str, Any]]:
    """Return basic information for every issuer in the database.

    Returns:
        A list where each element has the keys ``issuer_id``, ``name`` and ``ticker``.
    """

    return list_all_issuers()


@_make_tool
def get_issuer_id_by_name_tool(name: str) -> int:
    """Resolve an *issuer_id* from the company name.

    Args:
        name: Company name (case-insensitive, e.g. "Motorola").

    Returns:
        Internal integer identifier of the issuer.
    """

    return get_issuer_id_by_name(name)


@_make_tool
def list_repurchase_periods_for_issuer_and_year_tool(issuer_id: int, year: int) -> List[Dict[str, Any]]:
    """List every repurchase period for *issuer_id* that **starts** in *year*.

    Args:
        issuer_id: Internal identifier obtained from ``get_issuer_id_by_name``.
        year:      Calendar year (e.g. 2007).

    Returns:
        A list of dicts, each containing ``period_id``, ``label``, ``start_date`` and ``end_date``.
    """

    return list_repurchase_periods_for_issuer_and_year(issuer_id, year)


@_make_tool
def list_period_ids_on_or_after_tool(issuer_id: int, year: int, cutoff_iso: str) -> List[int]:
    """Return ``period_id`` values for periods whose *start_date* ≥ *cutoff_iso*.

    Args:
        issuer_id: Company identifier.
        year:       Calendar year to search within.
        cutoff_iso: Inclusive cut-off expressed as ``YYYY-MM-DD`` (e.g. "2007-11-24").

    Returns:
        Sorted list of integer ``period_id`` values that meet the criterion.
    """

    periods = list_repurchase_periods_for_issuer_and_year(issuer_id, year)
    return filter_period_ids_starting_on_or_after(periods, cutoff_iso)


@_make_tool
def get_total_shares_in_period_tool(period_id: int) -> int:
    """Return total shares repurchased in a single period.

    Args:
        period_id: Identifier returned by one of the period-listing tools.

    Returns:
        Number of shares repurchased during that period.
    """

    return get_total_shares_in_period(period_id)


@_make_tool
def get_yearly_total_shares_for_issuer_tool(issuer_id: int, year: int) -> int:
    """Return the *summary* total shares repurchased by an issuer in a year.

    Args:
        issuer_id: Company identifier.
        year:      Calendar year (e.g. 2007).

    Returns:
        Aggregate number of shares repurchased in the specified year.
    """

    return get_yearly_total_shares_for_issuer(issuer_id, year)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute a formatted percentage string.

    Args:
        part:     Numerator.
        whole:    Denominator (must be non-zero).
        decimals: Number of decimal places.  Default is 1.

    Returns:
        Percentage formatted like ``74.3%``.
    """

    return compute_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Distraction tools (not required for the optimal reasoning path)            
# ---------------------------------------------------------------------------


@_make_tool
def get_daily_close_price_tool(ticker: str, trade_day: str) -> float:
    """Return the synthetic closing price for *ticker* on *trade_day*.

    Args:
        ticker:     Stock ticker symbol (e.g. "MOT").
        trade_day:  Date in ``YYYY-MM-DD`` format.

    Returns:
        Closing price (float).
    """

    return get_daily_close_price(ticker, trade_day)


@_make_tool
def list_exchange_rates_tool(start_date: str, end_date: str, ccy_pair: str = "USD/EUR") -> List[Dict[str, Any]]:
    """Return daily FX rates for *ccy_pair* over the specified range.

    Args:
        start_date: Start date (inclusive) ``YYYY-MM-DD``.
        end_date:   End date (inclusive) ``YYYY-MM-DD``.
        ccy_pair:   Currency pair, default ``USD/EUR``.

    Returns:
        List of dicts with keys ``trade_day`` and ``rate``.
    """

    return list_exchange_rates(start_date, end_date, ccy_pair)


@_make_tool
def list_equity_comp_transactions_for_employee_tool(issuer_id: int, emp_id: int) -> List[Dict[str, Any]]:
    """Return equity-comp transactions for *emp_id* (decoy).

    Args:
        issuer_id: Company identifier.
        emp_id:    Employee identifier.

    Returns:
        List of transactions with keys ``txn_date``, ``shares`` and ``type``.
    """

    return list_equity_comp_transactions_for_employee(issuer_id, emp_id)

###############################################################################
# 2️⃣  Build the ToolCallingAgent wired with all wrapper tools                #
###############################################################################

_ALL_TOOLS = [
    list_all_issuers_tool,
    get_issuer_id_by_name_tool,
    list_repurchase_periods_for_issuer_and_year_tool,
    list_period_ids_on_or_after_tool,
    get_total_shares_in_period_tool,
    get_yearly_total_shares_for_issuer_tool,
    compute_percentage_tool,
    # distractions
    get_daily_close_price_tool,
    list_exchange_rates_tool,
    list_equity_comp_transactions_for_employee_tool,
]


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Name of the chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    OpenAI API key (or equivalent depending on provider).
        api_base:   Alternate API base URL (optional).

    Returns:
        Configured ``ToolCallingAgent``.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Deterministic fallback – usable in offline/CI environments             #
###############################################################################


def _offline_direct_answer() -> str:
    """Compute the correct answer deterministically (no LLM required)."""

    from correct_plan_augmented import shares_purchased_after_cutoff, COMPANY_NAME, YEAR_OF_INTEREST
    from tools_augmented import get_issuer_id_by_name, get_yearly_total_shares_for_issuer, compute_percentage

    issuer_id = get_issuer_id_by_name(COMPANY_NAME)
    total_yr = get_yearly_total_shares_for_issuer(issuer_id, YEAR_OF_INTEREST)
    part = shares_purchased_after_cutoff()
    return compute_percentage(part, total_yr, decimals=1)

###############################################################################
# 4️⃣  CLI entry-point                                                        #
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ToolCallingAgent to answer the financial question.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--offline", action="store_true", help="Skip the LLM and compute deterministically (for tests)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution mode ------------------------------------------------
    if args.offline or (args.api_key is None and os.environ.get("ALLOW_OFFLINE_AGENT") == "1"):
        answer = _offline_direct_answer()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "note": "Computed via deterministic fallback; no LLM called."
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": [str(m) for m in result.messages],
        }

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
