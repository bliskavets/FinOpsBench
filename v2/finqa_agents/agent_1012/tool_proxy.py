from __future__ import annotations

"""tool_proxy.py
A thin wrapper layer that converts the public helpers in ``tools_augmented.py``
into *smolagents*-compatible Tool objects.  The key requirement is that every
function exposed to the LLM must have a JSON-serialisable signature so that the
OpenAI function-calling schema can be generated without errors.

In the previous attempt, the wrapper ``filter_period_ids_starting_on_or_after_"
function accepted a parameter of type ``List[Dict[str, Any]]``.  That generic
``Any`` type caused schema generation to fail ("'any' is not valid under any
of the given schemas").  The simplest remedy is to *omit* that function from
what we actually pass to the agent – it is not essential because we already
expose a higher-level helper that takes only primitive arguments.
"""

from typing import Dict, List, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic imports – these hit the SQLite DB under the hood.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_issuers,
    get_issuer_id_by_name,
    list_repurchase_periods_for_issuer_and_year,
    filter_period_ids_starting_on_or_after,  # kept for internal use only
    get_total_shares_in_period,
    get_yearly_total_shares_for_issuer,
    compute_percentage,
    # ---- distractions ----------------------------------------------------
    get_daily_close_price,
    list_exchange_rates,
    list_equity_comp_transactions_for_employee,
)

###############################################################################
# 1️⃣  Core wrappers – *only* primitives/arrays in the signatures             #
###############################################################################


@_make_tool
def list_all_issuers_tool() -> List[Dict[str, Any]]:
    """Return basic information for every issuer in the database.

    Returns:
        A list where each element has the keys ``issuer_id``, ``name`` and
        ``ticker``.
    """

    return list_all_issuers()


@_make_tool
def get_issuer_id_by_name_tool(name: str) -> int:
    """Resolve an ``issuer_id`` from the (case-insensitive) company name.

    Args:
        name: Company name such as ``"Motorola"``.

    Returns:
        Internal integer identifier of that issuer.
    """

    return get_issuer_id_by_name(name)


@_make_tool
def list_repurchase_periods_for_issuer_and_year_tool(issuer_id: int, year: int) -> List[Dict[str, Any]]:
    """List all repurchase periods for *issuer_id* that **start** in *year*.

    Args:
        issuer_id: Integer identifier obtained from
                    ``get_issuer_id_by_name_tool``.
        year:       Calendar year, e.g. ``2007``.

    Returns:
        A list of dictionaries containing ``period_id``, ``label``,
        ``start_date`` and ``end_date``.
    """

    return list_repurchase_periods_for_issuer_and_year(issuer_id, year)


@_make_tool
def list_period_ids_on_or_after_tool(issuer_id: int, year: int, cutoff_iso: str) -> List[int]:
    """Utility that returns *only* the ``period_id`` values whose *start_date* ≥ *cutoff_iso*.

    Args:
        issuer_id: Company identifier.
        year:       Year to inspect (e.g. 2007).
        cutoff_iso: Inclusive cut-off date in ``YYYY-MM-DD`` format.

    Returns:
        List of integer ``period_id`` values meeting the criterion.
    """

    periods = list_repurchase_periods_for_issuer_and_year(issuer_id, year)
    return filter_period_ids_starting_on_or_after(periods, cutoff_iso)


@_make_tool
def get_total_shares_in_period_tool(period_id: int) -> int:
    """Return the aggregate shares repurchased within a single period.

    Args:
        period_id: Identifier of the repurchase period.

    Returns:
        Number of shares repurchased in that period.
    """

    return get_total_shares_in_period(period_id)


@_make_tool
def get_yearly_total_shares_for_issuer_tool(issuer_id: int, year: int) -> int:
    """Return the total number of shares the issuer repurchased in *year*.

    Args:
        issuer_id: Company identifier.
        year:       Calendar year.

    Returns:
        Aggregate share count for that year.
    """

    return get_yearly_total_shares_for_issuer(issuer_id, year)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a percentage with the requested precision.

    Args:
        part:     Numerator.
        whole:    Denominator (non-zero).
        decimals: Decimal places (default 1).

    Returns:
        Formatted percentage string, e.g. ``"74.3%"``.
    """

    return compute_percentage(part, whole, decimals)

###############################################################################
# 2️⃣  Auxiliary / distraction wrappers – not needed for the optimal chain  #
###############################################################################


@_make_tool
def get_daily_close_price_tool(ticker: str, trade_day: str) -> float:
    """Return the synthetic closing price for *ticker* on *trade_day*.

    Args:
        ticker:    Stock symbol, e.g. ``"MOT"``.
        trade_day: Date in ``YYYY-MM-DD`` format.

    Returns:
        Closing price as a float.
    """

    return get_daily_close_price(ticker, trade_day)


@_make_tool
def list_exchange_rates_tool(start_date: str, end_date: str, ccy_pair: str = "USD/EUR") -> List[Dict[str, Any]]:
    """Return daily FX rates for *ccy_pair* over the specified date range.

    Args:
        start_date: Inclusive start date (``YYYY-MM-DD``).
        end_date:   Inclusive end date (``YYYY-MM-DD``).
        ccy_pair:   Currency pair, default ``"USD/EUR"``.

    Returns:
        List of dicts each containing ``trade_day`` and ``rate``.
    """

    return list_exchange_rates(start_date, end_date, ccy_pair)


@_make_tool
def list_equity_comp_transactions_for_employee_tool(issuer_id: int, emp_id: int) -> List[Dict[str, Any]]:
    """Return equity-compensation transactions for *emp_id* (decoy data).

    Args:
        issuer_id: Company identifier.
        emp_id:    Employee identifier.

    Returns:
        List of dicts with ``txn_date``, ``shares`` and ``type``.
    """

    return list_equity_comp_transactions_for_employee(issuer_id, emp_id)

###############################################################################
# 3️⃣  What agent_runner.py imports                                          #
###############################################################################

# NOTE: The problematic ``filter_period_ids_starting_on_or_after_tool`` is
# deliberately *omitted* to avoid JSON-schema generation issues.  The
# higher-level ``list_period_ids_on_or_after_tool`` provides equivalent
# functionality while keeping the signature JSON-friendly.

TOOLS = [
    # Core
    list_all_issuers_tool,
    get_issuer_id_by_name_tool,
    list_repurchase_periods_for_issuer_and_year_tool,
    list_period_ids_on_or_after_tool,
    get_total_shares_in_period_tool,
    get_yearly_total_shares_for_issuer_tool,
    compute_percentage_tool,
    # Distractions
    get_daily_close_price_tool,
    list_exchange_rates_tool,
    list_equity_comp_transactions_for_employee_tool,
]
