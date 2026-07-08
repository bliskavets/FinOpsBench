from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helpers from *tools_augmented.py* as fully-fledged
*smolagents* tools.  The important public symbol is ``TOOLS`` – an ordered list
of the decorated tool callables that *agent_runner.py* will hand to the LLM
agent.

Every function’s docstring follows the **Google** style required by the
*smolagents* JSON-schema extractor: each argument is listed under an ``Args:``
section and the overall purpose of the tool is described in a first–sentence
summary line.
"""

from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Gracefully handle environments where *smolagents* is not installed.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – offline / unit-test fallback

    def _make_tool(fn=None, **_kwargs):  # type: ignore
        """A stub decorator that leaves the wrapped function untouched."""

        def _decorator(f):  # noqa: D401 – simple passthrough
            return f

        return _decorator(fn) if fn is not None else _decorator

# ---------------------------------------------------------------------------
# Import the **raw** helper functions that perform the business logic.
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_total_dividend,
    compute_average_dividend_amount,
    fetch_company_id,
    get_dividend_amount_by_id,
    get_dividends_between_dates,
    get_latest_dividend_id,
    list_companies,
)

# ---------------------------------------------------------------------------
# Thin wrappers – these get decorated so the agent can call them.
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[Dict[str, Any]]:
    """Return basic information (``id``, ``name``, ``ticker``) for every company.

    Returns:
        A list where each element is a dict with keys ``id``, ``name`` and
        ``ticker``.
    """

    return list_companies()


@_make_tool
def fetch_company_id_tool(ticker: str) -> Optional[int]:
    """Translate a stock-ticker symbol to its internal numeric company id.

    Args:
        ticker: The stock ticker symbol, e.g. ``"ACM"``.  The lookup is
            case-insensitive.

    Returns:
        The company id associated with the ticker, or ``None`` if no match is
        found.
    """

    return fetch_company_id(ticker)


@_make_tool
def get_dividends_between_dates_tool(
    company_id: int, start_date: str, end_date: str
) -> List[Dict[str, Any]]:
    """Fetch dividend rows whose *record date* falls within a date range.

    Args:
        company_id: Numeric id of the company of interest.
        start_date: Lower bound (inclusive) expressed like ``"January 01 2014"``.
        end_date:   Upper bound (inclusive) expressed like ``"December 31 2014"``.

    Returns:
        A list of dividend record dicts sorted by record date ascending.
    """

    return get_dividends_between_dates(company_id, start_date, end_date)


@_make_tool
def get_latest_dividend_id_tool(company_id: int, cutoff_date: str) -> Optional[int]:
    """Return the id of the most recent dividend declared on/before *cutoff_date*.

    Args:
        company_id: Numeric id of the company.
        cutoff_date: Date string such as ``"May 30 2014"``.

    Returns:
        The dividend id, or ``None`` if no eligible dividend exists.
    """

    return get_latest_dividend_id(company_id, cutoff_date)


@_make_tool
def get_dividend_amount_by_id_tool(dividend_id: int) -> Optional[float]:
    """Fetch the per-share dividend amount for a specific dividend row.

    Args:
        dividend_id: Primary-key id of the dividend record.

    Returns:
        The ``amount_per_share`` value, or ``None`` if the id is unknown.
    """

    return get_dividend_amount_by_id(dividend_id)


@_make_tool
def calculate_total_dividend_tool(amount_per_share: float, number_of_shares: int) -> float:
    """Multiply a per-share dividend amount by the number of shares held.

    Args:
        amount_per_share: Dividend declared per individual share (e.g. ``0.0425``).
        number_of_shares: How many shares are owned. Must be non-negative.

    Returns:
        The total cash dividend, rounded to 4 decimal places.
    """

    return calculate_total_dividend(amount_per_share, number_of_shares)


@_make_tool
def compute_average_dividend_amount_tool(company_id: int, year: int) -> Optional[float]:
    """Return the average per-share dividend a company paid during *year*.

    Args:
        company_id: Numeric id of the company.
        year: Four-digit calendar year (e.g. ``2014``).

    Returns:
        The average dividend amount for the given year, or ``None`` if the
        company paid no dividends that year.  This tool is included mainly as
        a decoy and is not needed for the benchmark solution.
    """

    return compute_average_dividend_amount(company_id, year)

# ---------------------------------------------------------------------------
# The ordered list that *agent_runner.py* imports.
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    fetch_company_id_tool,
    get_dividends_between_dates_tool,
    get_latest_dividend_id_tool,
    get_dividend_amount_by_id_tool,
    calculate_total_dividend_tool,
    compute_average_dividend_amount_tool,  # decoy
]
