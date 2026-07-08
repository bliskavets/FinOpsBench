from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes every callable from *tools_augmented.py* as a
*smolagents* compatible tool via the `@_make_tool` decorator.  The list of
wrapped callables is exported as the variable `TOOLS`, which is what
`agent_runner.py` expects to import.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific implementation layer – raw helpers that hit the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_metric_names,
    get_metric_id,
    list_calendar_years,
    get_year_id,
    get_financial_metric_value,
    calculate_percentage,
    format_percentage_to_whole_string,
    get_random_metric_value,  # decoy helper, still exposed
)

###############################################################################
# smolagents tool wrappers – EVERY docstring **must** describe parameters !!!!
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return every company name stored in the synthetic finance database.

    Returns:
        A list containing the full legal names of all companies present in the
        database.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a human-readable company name into its surrogate key.

    Args:
        company_name: The exact company name to look up (case-insensitive).

    Returns:
        The integer *company_id* corresponding to ``company_name``.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every financial metric name present in the database.

    Returns:
        A list of metric names (strings).
    """

    return list_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name into its surrogate key.

    Args:
        metric_name: Financial metric name, e.g. "Total Operating Revenues".

    Returns:
        The integer *metric_id* representing ``metric_name``.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return every calendar year for which data exists in the database.

    Returns:
        A list of four-digit calendar years (integers).
    """

    return list_calendar_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a four-digit calendar year into its surrogate key.

    Args:
        year: Calendar year (e.g. 2013).

    Returns:
        The integer *year_id* corresponding to ``year``.
    """

    return get_year_id(year)


@_make_tool
def get_financial_metric_value_tool(company_id: int, metric_id: int, year_id: int) -> int:
    """Return the numeric fact (in millions USD) for the provided dimension keys.

    Args:
        company_id: Surrogate key of the company.
        metric_id:  Surrogate key of the financial metric.
        year_id:    Surrogate key of the calendar year.

    Returns:
        The value (integer, millions of USD) stored in the *financials* table.
    """

    return get_financial_metric_value(company_id, metric_id, year_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* expressed as a percentage.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio; must be non-zero.

    Returns:
        The resulting percentage **without rounding** (e.g. 105.32).
    """

    return calculate_percentage(numerator, denominator)


@_make_tool
def format_percentage_to_whole_string_tool(value: float) -> str:
    """Round *value* to the nearest whole percent and append the "%" sign.

    Args:
        value: Percentage value as a float (e.g. 104.6).

    Returns:
        Human-friendly percentage string, e.g. "105%".
    """

    return format_percentage_to_whole_string(value)


###############################################################################
# Optional / distraction helper – not required for the optimal reasoning path
###############################################################################


@_make_tool
def get_random_metric_value_tool(company_name: str, year: int) -> Tuple[str, int]:
    """Return a *random* (metric_name, value) pair for the given company & year.

    Args:
        company_name: Company for which to fetch a random metric.
        year:         Calendar year.

    Returns:
        Tuple of ``(metric_name, value_mil)``.  Provided solely as a decoy.
    """

    return get_random_metric_value(company_name, year)


# ---------------------------------------------------------------------------
# Public export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_metric_names_tool,
    get_metric_id_tool,
    list_calendar_years_tool,
    get_year_id_tool,
    get_financial_metric_value_tool,
    calculate_percentage_tool,
    format_percentage_to_whole_string_tool,
    get_random_metric_value_tool,  # decoy
]
