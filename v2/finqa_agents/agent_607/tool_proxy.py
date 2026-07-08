from __future__ import annotations

"""tool_proxy.py
=================
Expose the helpers from *tools_augmented.py* as smolagents-compatible tools
and bundle them in the TOOLS list imported by ``agent_runner.py``.

The only change – compared with the previous, faulty version – is that **each
argument is now explicitly documented** in every docstring so that
`smolagents` can auto-generate a JSON schema for the tools.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (real business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    convert_natural_date_to_iso,
    find_company_id,
    get_normalised_value,
    compute_total_profit,
    # Distraction helpers
    list_sector_companies,
    get_close_price,
)

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################


@_make_tool
def convert_natural_date_to_iso_tool(date_str: str) -> str:  # noqa: D401
    """Convert a human-readable date to ISO format.

    Args:
        date_str: Natural-language date such as ``"may 31 2012"`` (case-insensitive).

    Returns:
        The same date expressed as an ISO-8601 string ``YYYY-MM-DD``.
    """

    return convert_natural_date_to_iso(date_str)


@_make_tool
def find_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Look up the internal numeric ID for a company.

    Args:
        company_name: Exact company name, e.g. ``"Global Payments"``.

    Returns:
        Integer identifier assigned to the company in the database.

    Raises:
        ValueError: If the company is not present in the database.
    """

    cid = find_company_id(company_name)
    if cid is None:
        raise ValueError(f"Company '{company_name}' not found in DB")
    return cid


@_make_tool
def get_normalised_value_tool(company_id: int, iso_date: str) -> float:  # noqa: D401
    """Fetch the $100-normalised cumulative value for a company/date.

    Args:
        company_id: Numeric company identifier obtained via
            :pyfunc:`find_company_id_tool`.
        iso_date:   Date in ISO format (``YYYY-MM-DD``).

    Returns:
        Cumulative value as a ``float``.

    Raises:
        ValueError: If the record does not exist in the DB.
    """

    val = get_normalised_value(company_id, iso_date)
    if val is None:
        raise ValueError("Cumulative value not found for supplied inputs")
    return val


@_make_tool
def compute_total_profit_tool(
    initial_investment: float, start_cum_value: float, end_cum_value: float
) -> int:  # noqa: D401
    """Compute the absolute dollar profit of an investment.

    Args:
        initial_investment: Principal amount in dollars (e.g. ``1_000_000``).
        start_cum_value:    $100-normalised cumulative value on the *start* date.
        end_cum_value:      $100-normalised cumulative value on the *end* date.

    Returns:
        Profit rounded to the nearest whole dollar (``int``).
    """

    return compute_total_profit(initial_investment, start_cum_value, end_cum_value)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal answer
###############################################################################


@_make_tool
def list_sector_companies_tool(sector_name: str) -> List[str]:  # noqa: D401
    """List companies that belong to a specified sector.  (Decoy tool)

    Args:
        sector_name: Sector label, e.g. ``"Information Technology"``.

    Returns:
        A list of company names that fall under the given sector.
    """

    return list_sector_companies(sector_name)


@_make_tool
def get_close_price_tool(company_name: str, iso_date: str) -> float:  # noqa: D401
    """Fetch the daily closing share price for a company/date.  (Decoy tool)

    Args:
        company_name: Company name whose price is requested.
        iso_date:     Date in ISO format (``YYYY-MM-DD``).

    Returns:
        Closing price as a ``float``.

    Raises:
        ValueError: If the specified price cannot be found.
    """

    price = get_close_price(company_name, iso_date)
    if price is None:
        raise ValueError("Close price unavailable for given inputs")
    return price

# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    convert_natural_date_to_iso_tool,
    find_company_id_tool,
    get_normalised_value_tool,
    compute_total_profit_tool,
    # Extras / distractions
    list_sector_companies_tool,
    get_close_price_tool,
]
