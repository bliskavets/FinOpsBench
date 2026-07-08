from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions contained in ``tools_augmented`` as
*smolagents*-compatible tools.  Each wrapper is **identical in behaviour** to
its underlying implementation – it merely adds the `@_make_tool` decorator
and a Google-style docstring so that *smolagents* can automatically derive a
JSON schema for tool calling.

The wrappers are deliberately minimal: they forward all positional arguments
to the original function and return the result unchanged.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual business logic lives here) -----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metrics,
    get_metric_id,
    list_years,
    get_year_id,
    lookup_amount,
    calculate_percentage_growth,
    format_percentage,
    get_random_financial_fact,
)

###############################################################################
# Wrapper functions – *all* parameters & return values are fully documented  #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the finance database.

    Returns:
        List[str]: A lexicographically-sorted list of company names.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a human-readable company name into its surrogate key.

    Args:
        company_name (str): Exact company name as recorded in the database –
            the lookup is case-sensitive.

    Returns:
        Optional[int]: Integer ID for the company or ``None`` if the name is
            not present.
    """

    return get_company_id(company_name)


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return every financial metric tracked inside the database.

    Returns:
        List[str]: Sorted list of metric labels (e.g. ``["revenue", "eps"]``).
    """

    return list_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Map a metric label such as ``"revenue"`` to its numeric identifier.

    Args:
        metric_name (str): Human-readable name of the metric to look up.

    Returns:
        Optional[int]: Surrogate key for *metric_name* or ``None`` when the
            metric cannot be found.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_tool() -> List[int]:
    """List every fiscal year for which data is available.

    Returns:
        List[int]: Years in ascending order (e.g. ``[2010, 2011, ...]``).
    """

    return list_years()


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Convert a calendar year to its internal surrogate key.

    Args:
        year (int): Four-digit calendar year (e.g. ``2014``).

    Returns:
        Optional[int]: Integer ID representing *year* or ``None`` if the year
            is not present in the dimension table.
    """

    return get_year_id(year)


@_make_tool
def lookup_amount_tool(company_id: int, metric_id: int, year_id: int) -> Optional[float]:
    """Retrieve the numeric amount (in millions USD) from the fact table.

    Args:
        company_id (int): Surrogate key returned by ``get_company_id_tool``.
        metric_id  (int): Surrogate key returned by ``get_metric_id_tool``.
        year_id    (int): Surrogate key returned by ``get_year_id_tool``.

    Returns:
        Optional[float]: Amount in millions of USD, or ``None`` when the tuple
            *(company, metric, year)* is missing.
    """

    return lookup_amount(company_id, metric_id, year_id)


@_make_tool
def calculate_percentage_growth_tool(new_value: float, old_value: float) -> float:
    """Compute the growth rate from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent (numerator) figure.
        old_value (float): The earlier (denominator) figure.

    Returns:
        float: Growth expressed as a percentage; e.g. ``2.5`` means 2.5 %.
    """

    return calculate_percentage_growth(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format ``value`` as a percentage string with fixed precision.

    Args:
        value (float): Numeric percentage (e.g. 2.456 → "2.456%" before
            rounding).
        decimals (int, optional): Number of digits to display after the decimal
            point.  Defaults to ``1``.

    Returns:
        str: Formatted percentage with a trailing percent sign, e.g. ``"2.5%"``.
    """

    return format_percentage(value, decimals)


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return a random – and usually irrelevant – piece of financial trivia.

    Returns:
        str: A whimsical fact string designed as a distractor for the agent.
    """

    return get_random_financial_fact()

###############################################################################
# Ordered list of callables consumed by *agent_runner.py* --------------------
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_metrics_tool,
    get_metric_id_tool,
    list_years_tool,
    get_year_id_tool,
    lookup_amount_tool,
    calculate_percentage_growth_tool,
    format_percentage_tool,
    get_random_financial_fact_tool,
]