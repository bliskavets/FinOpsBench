"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the same public interface as *tools_augmented.py* but in a
form that the **smolagents** framework can consume directly.  Each callable is
wrapped with the `@_make_tool` decorator which adds the JSON schema metadata
required for structured tool-calling.

Only very thin wrappers are implemented – all heavy lifting continues to live
inside `tools_augmented.py`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic – imported from the synthetic finance tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_dividend_per_share,
    get_company_id_by_name,
    get_quarterly_dividends_per_share,
    get_recent_stock_price,
    get_share_repurchases,
    get_total_dividends_paid,
    list_all_companies,
)

###############################################################################
# Wrapper helpers – fully typed & documented for *smolagents*
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:  # noqa: D401 – imperative
    """Return a catalogue of every company in the synthetic finance database.

    Returns:
        list[dict]:
            Each dictionary has the keys ``company_id`` (int), ``name`` (str)
            and ``ticker`` (str).
    """

    return list_all_companies()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Look up a company *by exact name* and return its numeric identifier.

    Args:
        company_name: The full legal name stored in the DB (case-insensitive).

    Returns:
        Optional[int]: ``company_id`` if the company exists, otherwise ``None``.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def get_total_dividends_paid_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> Optional[float]:
    """Total *cash* dividends actually **paid** during a fiscal year.

    Args:
        company_id: Numeric identifier of the company (see
            :pyfunc:`list_all_companies_tool`).
        fiscal_year: Fiscal year of interest (e.g. ``2015``).
        currency: ISO currency code to filter rows (default ``"USD"``).

    Returns:
        Optional[float]: Amount in *millions* of the stated currency, or
        ``None`` if not available.
    """
    return get_total_dividends_paid(company_id, fiscal_year, currency=currency)


@_make_tool
def get_quarterly_dividends_per_share_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> List[Tuple[int, float]]:
    """Per-share dividend declarations for each quarter in a fiscal year.

    Args:
        company_id: Numeric identifier.
        fiscal_year: Fiscal year under inspection.
        currency: Currency filter (default ``"USD"``).

    Returns:
        list[tuple[int, float]]: Sorted list of ``(quarter, per_share_amount)``
        pairs.  Returns an empty list when no data exist.
    """
    return get_quarterly_dividends_per_share(company_id, fiscal_year, currency=currency)


@_make_tool
def aggregate_dividend_per_share_tool(
    company_id: int,
    fiscal_year: int,
    currency: str = "USD",
) -> Optional[float]:
    """Sum per-share dividends across all four quarters of a fiscal year.

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Fiscal year of interest.
        currency: Currency filter (default ``"USD"``).

    Returns:
        Optional[float]: Year-total per-share dividend or ``None`` if absent.
    """
    return aggregate_dividend_per_share(company_id, fiscal_year, currency=currency)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def get_share_repurchases_tool(company_id: int, fiscal_year: int) -> Optional[float]:
    """Cash amounts spent on share repurchases (included for distraction).

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Fiscal year of interest.

    Returns:
        Optional[float]: Amount in millions if present, else ``None``.
    """
    return get_share_repurchases(company_id, fiscal_year)


@_make_tool
def get_recent_stock_price_tool(company_id: int, trade_date: str) -> Optional[float]:
    """Retrieve the closing stock price on a specific trade date (distractor).

    Args:
        company_id: Numeric identifier of the company.
        trade_date: Date in ISO format ``YYYY-MM-DD``.

    Returns:
        Optional[float]: Closing price or ``None`` when unavailable.
    """
    return get_recent_stock_price(company_id, trade_date)


###############################################################################
# Public export – the list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_id_by_name_tool,
    get_total_dividends_paid_tool,
    get_quarterly_dividends_per_share_tool,
    aggregate_dividend_per_share_tool,
    # Distractors
    get_share_repurchases_tool,
    get_recent_stock_price_tool,
]
