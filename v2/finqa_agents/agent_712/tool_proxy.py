from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions located in *tools_augmented.py*
through the `@tool` decorator supplied by HuggingFace **smolagents**.
Every wrapped helper includes a *fully-specified* docstring so that
**smolagents** can automatically derive a JSON schema for function
arguments.

The public list ``TOOLS`` is what *agent_runner.py* imports and hands to the
`ToolCallingAgent` constructor.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Raw helper functions that do the real work (SQLite queries, etc.)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_ticker,
    find_quarter_ids_for_company,
    get_price_value,
    get_average_open_close,
    get_quarter_label,
)

# ---------------------------------------------------------------------------
#  Wrapped helpers – each with a docstring that enumerates *all* parameters
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_by_ticker_tool(ticker: str) -> Optional[int]:
    """Return the internal ``companies.id`` that corresponds to *ticker*.

    Args:
        ticker: Stock symbol, e.g. ``"CE"``.

    Returns:
        The integer identifier for the company or ``None`` when the ticker
        is not present in the database.
    """

    return get_company_id_by_ticker(ticker)


@_make_tool
def find_quarter_ids_for_company_tool(
    company_id: int,
    month_keyword: Optional[str] = None,
    year: Optional[int] = None,
) -> List[int]:
    """List quarter record-IDs for *company_id* optionally filtered by month & year.

    Args:
        company_id: The primary-key obtained via
            :pyfunc:`get_company_id_by_ticker_tool`.
        month_keyword: Case-insensitive substring that must appear in
            the quarter's label (e.g. ``"September"``).  If ``None`` the
            filter is skipped.
        year: Four-digit calendar year that must appear in the label
            (e.g. ``2005``).  Pass ``None`` to disable the year filter.

    Returns:
        A list of ``quarters.id`` integers that satisfy the supplied
        filters.  If no quarters match, the list will be empty.
    """

    return find_quarter_ids_for_company(
        company_id, month_keyword=month_keyword, year=year
    )


@_make_tool
def get_price_value_tool(quarter_id: int, price_type: str) -> Optional[float]:
    """Fetch the numeric share-price for *price_type* within *quarter_id*.

    Args:
        quarter_id: Identifier produced by
            :pyfunc:`find_quarter_ids_for_company_tool`.
        price_type: One of ``"high"``, ``"low"``, ``"open"`` or ``"close"``.

    Returns:
        The requested price as a ``float`` or ``None`` if the
        *(quarter_id, price_type)* combination does not exist.
    """

    return get_price_value(quarter_id, price_type)


# -------------------------- supplementary / optional ------------------------

@_make_tool
def get_average_open_close_tool(quarter_id: int) -> Optional[float]:
    """Return the arithmetic mean of *open* and *close* prices for a quarter.

    Args:
        quarter_id: Identifier for the desired quarter.

    Returns:
        The average of the open & close prices rounded to four decimals, or
        ``None`` when either price is missing.
    """

    return get_average_open_close(quarter_id)


@_make_tool
def get_quarter_label_tool(quarter_id: int) -> Optional[str]:
    """Retrieve the descriptive label stored in ``quarters.label``.

    Args:
        quarter_id: Identifier for the desired quarter.

    Returns:
        The textual label (e.g. ``"Q3 2005 (quarter ended September 30 2005)"``)
        or ``None`` if the quarter id is invalid.
    """

    return get_quarter_label(quarter_id)


# ---------------------------------------------------------------------------
#  Public registry – consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_by_ticker_tool,
    find_quarter_ids_for_company_tool,
    get_price_value_tool,
    get_average_open_close_tool,
    get_quarter_label_tool,
]
