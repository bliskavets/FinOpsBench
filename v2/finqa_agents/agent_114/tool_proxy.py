from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Adapters that wrap the low-level helper functions defined in ``tools_augmented``
with the ``@tool`` decorator provided by HuggingFace *smolagents*.  Each wrapper
has a fully-specified Google-style docstring so that *smolagents* can generate a
JSON schema for the function signature.  The public list **TOOLS** aggregates
all callable tool objects and is imported by ``agent_runner.py``.
"""

from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helpers (talk to the SQLite database directly)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    list_all_company_tickers,
    get_company_identifier,
    list_all_tax_categories,
    get_category_identifier,
    get_years_with_liability,
    get_liability_amount,
    get_average_liability_for_company,
    get_average_liability_for_category,
)

# ---------------------------------------------------------------------------
# Try importing the real decorator; fall back to a no-op during offline tests.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover

    def _make_tool(fn):  # type: ignore  # noqa: D401
        """Placeholder decorator used when *smolagents* is absent."""

        return fn

# ---------------------------------------------------------------------------
# 1️⃣  Essential tools – required to reach the correct answer
# ---------------------------------------------------------------------------


@_make_tool
def list_all_company_tickers_tool() -> List[str]:
    """Return every company ticker stored in the database.

    Returns:
        Alphabetically-sorted list of ticker symbols (e.g. ``["AAPL", "PPG"]``).
    """

    return list_all_company_tickers()


@_make_tool
def get_company_identifier_tool(ticker: str) -> Optional[int]:
    """Translate a *ticker* such as ``"PPG"`` into the internal numeric ID.

    Args:
        ticker: Stock-market ticker symbol.

    Returns:
        Integer identifier or *None* if the ticker is unknown.
    """

    return get_company_identifier(ticker)


@_make_tool
def list_all_tax_categories_tool() -> List[Tuple[int, str]]:
    """List every tax-liability category present in the database.

    Returns:
        A list of tuples ``(category_id, description)`` ordered by
        ``category_id``.
    """

    return list_all_tax_categories()


@_make_tool
def get_category_identifier_tool(description_substr: str) -> Optional[int]:
    """Locate a category whose description contains a given substring.

    Args:
        description_substr: Case-insensitive substring to search for (e.g.
            ``"interest and penalties"``).

    Returns:
        Matching ``category_id`` or *None* if not found.
    """

    return get_category_identifier(description_substr)


@_make_tool
def get_years_with_liability_tool(company_id: int, category_id: int) -> List[int]:
    """Return the fiscal years that have a liability entry for the pair.

    Args:
        company_id: Internal company ID.
        category_id: Internal tax-category ID.

    Returns:
        Ascending list of years (e.g. ``[2011, 2012, 2013]``).
    """

    return get_years_with_liability(company_id, category_id)


@_make_tool
def get_liability_amount_tool(company_id: int, category_id: int, year: int) -> Optional[float]:
    """Fetch a single liability amount from the database.

    Args:
        company_id: Internal company ID.
        category_id: Internal category ID.
        year: Fiscal year (four-digit integer, e.g. ``2013``).

    Returns:
        Liability amount in *millions of U.S. dollars* or *None* if no data is
        present.
    """

    return get_liability_amount(company_id, category_id, year)

# ---------------------------------------------------------------------------
# 2️⃣  Supplemental / distraction tools – not essential for the task
# ---------------------------------------------------------------------------


@_make_tool
def get_average_liability_for_company_tool(company_id: int) -> float:
    """Compute the arithmetic mean of **all** liabilities booked by a company.

    Args:
        company_id: Internal identifier of the company whose average liability
            should be calculated.

    Returns:
        The arithmetic mean of the ``amount_millions`` column across every
        record that belongs to *company_id*.
    """

    return get_average_liability_for_company(company_id)


@_make_tool
def get_average_liability_for_category_tool(category_id: int) -> float:
    """Compute the mean liability for a category across companies & years.

    Args:
        category_id: Internal identifier of the tax-liability category.

    Returns:
        The arithmetic mean (in millions of U.S. dollars) of
        ``amount_millions`` for the specified *category_id*.
    """

    return get_average_liability_for_category(category_id)

# ---------------------------------------------------------------------------
# Export the list that ``agent_runner.py`` will import.
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_company_tickers_tool,
    get_company_identifier_tool,
    list_all_tax_categories_tool,
    get_category_identifier_tool,
    get_years_with_liability_tool,
    get_liability_amount_tool,
    get_average_liability_for_company_tool,
    get_average_liability_for_category_tool,
]
