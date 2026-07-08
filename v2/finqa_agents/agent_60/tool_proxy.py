from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------
Expose every finance-domain helper function defined in *tools_augmented.py* as
smolagents-compatible tools.  Each wrapper simply forwards its call to the
underlying implementation but adds a fully-specified Google-style docstring so
that *smolagents* can auto-generate a JSON schema for tool invocation.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_company_securities,
    list_securities_by_category,
    get_security_fair_value,
    get_company_yearly_fair_value_sum,
    calculate_percent_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Wrap helpers with @_make_tool so smolagents can discover and use them
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the finance database.

    Returns:
        list[str]: Every distinct company name ordered alphabetically.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401 – plain wrapper
    """Translate a *company name* to its internal numeric identifier.

    Args:
        company_name: The exact company name stored in the database.  The match
            is case-sensitive.

    Returns:
        int: Unique ``company_id`` corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def list_company_securities_tool(
    company_id: int,
    category: Optional[str] = None,
    reporting_level: Optional[int] = None,
) -> List[Tuple[int, str, str, int]]:
    """Return securities that belong to a company, with optional filters.

    Args:
        company_id: Internal numeric identifier for the company (see
            :pyfunc:`get_company_id_tool`).
        category: If provided, restrict the results to a particular security
            *category* such as ``"ARS"`` or ``"Municipal Bonds"``.
        reporting_level: If provided, restrict to a given fair-value hierarchy
            level (1, 2 or 3).

    Returns:
        list[tuple]: Each tuple is ``(security_id, name, category,
        reporting_level)``.
    """

    return list_company_securities(
        company_id, category=category, reporting_level=reporting_level
    )


@_make_tool
def list_securities_by_category_tool(category: str) -> List[Tuple[int, str, int]]:
    """Return *all* securities (across companies) that fit a given category.

    Args:
        category: Security category label, e.g. ``"ARS"``.

    Returns:
        list[tuple]: Tuples of ``(security_id, name, reporting_level)``.
    """

    return list_securities_by_category(category)


@_make_tool
def get_security_fair_value_tool(security_id: int, year: int) -> float:
    """Return the year-end **fair value** for a specific security & year.

    Args:
        security_id: Identifier of the security (from one of the *list* tools).
        year: Calendar year, e.g. ``2008`` or ``2009``.

    Returns:
        float: Fair value expressed in *millions* of USD.
    """

    return get_security_fair_value(security_id, year)


@_make_tool
def get_company_yearly_fair_value_sum_tool(
    company_id: int,
    year: int,
    reporting_level: Optional[int] = None,
) -> float:
    """Aggregate fair value across **all** securities of a company for a year.

    Args:
        company_id: Numeric company identifier.
        year: Calendar year to aggregate.
        reporting_level: If provided, limit the aggregation to securities that
            belong to the specified fair-value hierarchy level (1, 2, or 3).

    Returns:
        float: Aggregated fair value (millions USD).
    """

    return get_company_yearly_fair_value_sum(
        company_id, year, reporting_level=reporting_level
    )


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the signed percent change between two numeric values.

    Args:
        old_value: Starting value (denominator).
        new_value: Ending value (numerator).

    Returns:
        float: Percent change expressed as a signed number, e.g. ``-6.25``.
    """

    return calculate_percent_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, digits: int = 2) -> str:
    """Format a numeric percentage into a human-readable string.

    Args:
        value: Numeric percent value, e.g. ``-6.25``.
        digits: Number of decimal digits to include in the formatted output.
            Defaults to 2.

    Returns:
        str: Percentage string such as ``"-6.25%"``.
    """

    return format_percentage(value, digits=digits)


# ---------------------------------------------------------------------------
# Public list of tool objects (imported by *agent_runner.py*)
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_company_securities_tool,
    list_securities_by_category_tool,
    get_security_fair_value_tool,
    get_company_yearly_fair_value_sum_tool,
    calculate_percent_change_tool,
    format_percentage_tool,
]
