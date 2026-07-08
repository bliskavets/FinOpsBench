from __future__ import annotations

"""tool_proxy.py
Wrap the public functions in *tools_augmented.py* with the
`@_make_tool` decorator from HuggingFace’s **smolagents** so that
`agent_runner.py` can import a TOOLS list that the LLM is allowed to
invoke.

The wrappers merely enrich the original functions with docstrings that
follow the Google-style *Args / Returns* convention required by
`smolagents` for automatic JSON-schema generation.
"""

from typing import List, Optional

from tools_augmented import (
    resolve_company_id,
    list_company_fiscal_years,
    get_cumulative_value,
    compute_percentage_change,
    list_all_companies,
    get_random_financial_fact,
)

# ---------------------------------------------------------------------------
# smolagents tool decorator – turns a callable into a Tool object
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore


@_make_tool
def resolve_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric *company_id* for *company_name*.

    Args:
        company_name: Human-readable company name, e.g. "apple inc." (case-insensitive).

    Returns:
        The integer company_id or ``None`` if the company cannot be found.
    """

    return resolve_company_id(company_name)


@_make_tool
def list_company_fiscal_years_tool(company_name: str) -> List[int]:
    """List all fiscal years for which cumulative-return data exists.

    Args:
        company_name: Company name (case-insensitive).

    Returns:
        A sorted list of fiscal-year integers (e.g. ``[2008, 2009, …]``).
    """

    return list_company_fiscal_years(company_name)


@_make_tool
def get_cumulative_value_tool(company_name: str, fiscal_year: int) -> float:
    """Return the dollar value of a $100 investment at the specified year end.

    Args:
        company_name: Company name (case-insensitive).
        fiscal_year: Fiscal year of interest – e.g. ``2013``.

    Returns:
        The cumulative value in US dollars (float).
    """

    return get_cumulative_value(company_name, fiscal_year)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Starting numeric value.
        end_value:  Ending numeric value.

    Returns:
        Percentage change rounded to the nearest whole percent (float).
    """

    return compute_percentage_change(start_value, end_value)


# ---------------------------------------------------------------------------
# Auxiliary / distraction tools – exposed for completeness
# ---------------------------------------------------------------------------


@_make_tool
def list_all_companies_tool(category_filter: Optional[str] = None) -> List[str]:
    """Return the names of all companies / indices in the database.

    Args:
        category_filter: Optional string limiting the results to a given
            category such as "stock" or "index".  If ``None`` (default), all
            entities are returned.

    Returns:
        A list of company or index names as strings.
    """

    return list_all_companies(category_filter)


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return a random financial trivia fact (purely decorative).

    Args:
        None

    Returns:
        A short trivia string.
    """

    return get_random_financial_fact()


# ---------------------------------------------------------------------------
# Tool registry imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_company_id_tool,
    list_company_fiscal_years_tool,
    get_cumulative_value_tool,
    compute_percentage_change_tool,
    list_all_companies_tool,
    get_random_financial_fact_tool,
]
