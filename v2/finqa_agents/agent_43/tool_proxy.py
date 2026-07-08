from __future__ import annotations

"""
Expose the helpers in *tools_augmented.py* as **smolagents-compatible** tools.

Each wrapper function:
  • is decorated with `@_make_tool` so that *smolagents* can register it.
  • contains full Google-style docstrings with *Args* and *Returns* sections.
    The library relies on these sections to build a JSON schema; therefore *all*
    parameters **must** be documented – otherwise a `DocstringParsingException`
    is raised.

The list `TOOLS` is what `agent_runner.py` imports and hands to the agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic – thinly wrapped so that smolagents can infer type schemas
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_year_id,
    get_threshold_id,
    get_total_trading_days_by_ids,
    get_gain_days_above_threshold_by_ids,
    calculate_percentage,
    list_all_companies,
    get_department_names,
    get_daily_price,
)

# ---------------------------------------------------------------------------
# Core tools required to solve the task
# ---------------------------------------------------------------------------

@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the *internal* numeric ID for a company.

    Args:
        company_name: Exact, official company name (case-sensitive).

    Returns:
        Surrogate key (``int``) that uniquely identifies the company in the
        database.
    """
    return get_company_id(company_name)


@_make_tool
def get_year_id_tool(year: int) -> int:  # noqa: D401
    """Translate a calendar year into its internal ID.

    Args:
        year: Four-digit calendar year (e.g., ``2012``).

    Returns:
        Surrogate key (``int``) representing the fiscal year row.
    """
    return get_year_id(year)


@_make_tool
def get_threshold_id_tool(threshold_millions: int) -> int:  # noqa: D401
    """Return the ID for a gain-threshold amount.

    Args:
        threshold_millions: Monetary threshold expressed **in millions of USD**
            (e.g., ``200`` for USD 200 million).

    Returns:
        Surrogate key (``int``) for the given threshold.
    """
    return get_threshold_id(threshold_millions)


@_make_tool
def get_total_trading_days_by_ids_tool(company_id: int, year_id: int) -> int:  # noqa: D401
    """Fetch the total number of trading days for the given company/year.

    Args:
        company_id: Surrogate key obtained via ``get_company_id_tool``.
        year_id: Surrogate key obtained via ``get_year_id_tool``.

    Returns:
        Total trading-day count (``int``).
    """
    return get_total_trading_days_by_ids(company_id, year_id)


@_make_tool
def get_gain_days_above_threshold_by_ids_tool(
    company_id: int, year_id: int, threshold_id: int
) -> int:  # noqa: D401
    """Return how many days gains exceeded the threshold for the IDs.

    Args:
        company_id: Company surrogate key.
        year_id: Year surrogate key.
        threshold_id: Threshold surrogate key.

    Returns:
        Integer count of days where gains were above the specified threshold.
    """
    return get_gain_days_above_threshold_by_ids(company_id, year_id, threshold_id)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:  # noqa: D401
    """Compute ``part / whole`` expressed as a percentage string.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation.
        decimals: Number of decimal places to include in the result; defaults
            to ``1``.

    Returns:
        Percentage formatted as a string, e.g. ``"3.1%"``.
    """
    return calculate_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Additional distraction / exploration tools (not required for the answer)
# ---------------------------------------------------------------------------

@_make_tool
def list_all_companies_tool() -> List[str]:  # noqa: D401
    """Return an alphabetically sorted list of company names in the database.

    Args:
        None

    Returns:
        A list of company names (``List[str]``).
    """
    return list_all_companies()


@_make_tool
def get_department_names_tool() -> List[str]:  # noqa: D401
    """Return the names of corporate departments stored in the DB.

    Args:
        None

    Returns:
        A list of department names (``List[str]``).
    """
    return get_department_names()


@_make_tool
def get_daily_price_tool(company_name: str, date: str) -> Optional[float]:  # noqa: D401
    """Fetch the *closing* share price for a company on a given date.

    Args:
        company_name: Exact company name (must exist in the DB).
        date: ISO-8601 date string (``YYYY-MM-DD``).

    Returns:
        Closing price as ``float`` if available, else ``None``.
    """
    return get_daily_price(company_name, date)

# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    get_year_id_tool,
    get_threshold_id_tool,
    get_total_trading_days_by_ids_tool,
    get_gain_days_above_threshold_by_ids_tool,
    calculate_percentage_tool,
    # Distraction tools
    list_all_companies_tool,
    get_department_names_tool,
    get_daily_price_tool,
]
