from __future__ import annotations

"""tool_proxy.py – Adapters that expose the helper functions implemented in
*tools_augmented.py* to HuggingFace's *smolagents* framework.  Each adapter is
wrapped with the ``@_make_tool`` decorator so that *smolagents* can auto-
generate the JSON schema required for function calling.

Only a minimal but sufficient subset of tools is exported via the ``TOOLS``
list that is imported by *agent_runner.py*.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool
from pydantic import BaseModel, Field  # type: ignore – present in the runtime

from tools_augmented import (
    list_available_segments,
    get_segment_id,
    get_narrative_growth_percent,
    get_supported_currencies,
    get_usd_conversion_rate,
    get_sales_transactions,
    sum_transactions_usd,
)

###############################################################################
# Pydantic data model used in two of the tools                                #
###############################################################################


class Transaction(BaseModel):
    """Dataclass representing a single quarterly sales transaction.

    Attributes
    ----------
    quarter : int
        Fiscal quarter number (1–4).
    currency : str
        ISO-4217 currency code, e.g. ``"USD"`` or ``"EUR"``.
    amount : float
        Amount *expressed in the original currency*.
    """

    quarter: int = Field(..., description="Fiscal quarter number (1–4)")
    currency: str = Field(..., description="ISO currency code – e.g. 'USD'")
    amount: float = Field(..., description="Amount recorded in the given currency")


###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return all business-segment names stored in the internal database.

    Returns
    -------
    List[str]
        Alphabetically-sorted list of segment names.
    """

    return list_available_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> Optional[int]:
    """Translate a human-readable segment name into its numeric identifier.

    Args:
        segment_name: Exact segment name (case-sensitive)
            as returned by :pyfunc:`list_available_segments_tool`.

    Returns
    -------
    Optional[int]
        Integer identifier used inside the database, or ``None`` if the segment
        does not exist.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_narrative_growth_percent_tool(segment_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the growth percentage explicitly disclosed in the narrative.

    Args:
        segment_name: Business-segment name whose growth is requested.
        start_year: Fiscal year serving as the base for the comparison.
        end_year: Fiscal year being compared against *start_year*.

    Returns
    -------
    Optional[float]
        Growth percentage (e.g. ``7.0`` for **+7 %**) if disclosed, otherwise
        ``None``.
    """

    return get_narrative_growth_percent(segment_name, start_year, end_year)


@_make_tool
def get_supported_currencies_tool() -> List[str]:
    """List all ISO currency codes present in the database.

    Returns
    -------
    List[str]
        List of currency codes, e.g. ``["EUR", "USD"]``.
    """

    return get_supported_currencies()


@_make_tool
def get_usd_conversion_rate_tool(currency_code: str, year: int) -> Optional[float]:
    """Return the average USD-per-unit FX rate for *currency_code* and *year*.

    Args:
        currency_code: ISO currency code (for example ``"EUR"``).
        year: Fiscal year whose average exchange rate is requested.

    Returns
    -------
    Optional[float]
        USD value of one currency unit in the supplied year, or ``None`` if the
        rate is unavailable.
    """

    return get_usd_conversion_rate(currency_code, year)


@_make_tool
def get_sales_transactions_tool(segment_name: str, year: int) -> List[Transaction]:
    """Return quarterly third-party-sales transactions for a segment & year.

    Args:
        segment_name: Business-segment name.
        year: Fiscal year whose transactions should be retrieved.

    Returns
    -------
    List[Transaction]
        A list where each element contains the quarter number, currency code
        and amount of one transaction.
    """

    rows: List[Tuple[int, str, float]] = get_sales_transactions(segment_name, year)
    return [Transaction(quarter=q, currency=cur, amount=amt) for (q, cur, amt) in rows]


@_make_tool
def sum_transactions_usd_tool(transactions: List[Transaction], year: int) -> float:
    """Convert and sum *transactions* into their USD equivalent.

    Args:
        transactions: List of :class:`Transaction` objects that should be
            converted to USD and aggregated.
        year: Fiscal year whose FX rates will be used for the conversion.

    Returns
    -------
    float
        Total value (rounded to two decimals) of *transactions* expressed in
        USD.
    """

    tuples: List[Tuple[int, str, float]] = [
        (t.quarter, t.currency, t.amount) for t in transactions
    ]
    return sum_transactions_usd(tuples, year)


###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    list_available_segments_tool,
    get_segment_id_tool,
    get_narrative_growth_percent_tool,
    get_supported_currencies_tool,
    get_usd_conversion_rate_tool,
    get_sales_transactions_tool,
    sum_transactions_usd_tool,
]
