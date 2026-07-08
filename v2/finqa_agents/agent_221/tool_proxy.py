from __future__ import annotations

"""tool_proxy.py – Exposes the domain helper functions from *tools_augmented.py*
via HuggingFace's *smolagents* `@tool` decorator.  The global ``TOOLS`` list is
imported by *agent_runner.py* and therefore **must** contain every decorated
callable in the exact order declared.

Important:  *smolagents* inspects a tool’s docstring to auto-generate a JSON
schema.  Each parameter appearing in the function signature **must** be
explicitly documented in an ``Args:`` section, otherwise a
``DocstringParsingException`` is raised at import-time.  The previous version
missed the argument descriptions for ``get_metric_values_for_years_tool`` which
triggered the crash shown in the traceback.  All docstrings below have been
expanded to satisfy those requirements.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain helpers                                                   
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    list_all_metric_aliases,
    resolve_metric_alias,
    get_metric_value,
    get_metric_values_for_years,
    calculate_percentage_change,
    format_percentage,
    get_random_financial_quote,
)

###############################################################################
#  Wrapped helpers                                                            #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return every company name stored in the synthetic finance database.

    Args:
        None

    Returns:
        List[str]: Alphabetically sorted list of company names.
    """

    return list_all_companies()


@_make_tool
def list_all_metric_aliases_tool() -> List[str]:
    """Return all metric aliases recorded in the database.

    Args:
        None

    Returns:
        List[str]: Human-readable aliases that map to canonical metric names.
    """

    return list_all_metric_aliases()


@_make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Resolve a human-readable *alias* to its canonical metric name.

    Args:
        alias (str): Example – "weighted average shares outstanding for diluted net earnings per share".

    Returns:
        str: Canonical metric identifier, e.g. ``weighted_avg_shares_diluted``.
    """

    return resolve_metric_alias(alias)


@_make_tool
def get_metric_value_tool(
    metric_name_or_alias: str,
    year: int,
    company_name: Optional[str] = None,
) -> float:
    """Retrieve the numeric value for (*metric*, *year*, *company*).

    Args:
        metric_name_or_alias (str): Canonical metric name **or** any known alias.
        year (int): Four-digit fiscal year (e.g. 2008).
        company_name (str, optional): Target company. If *None*, the default entity is used.

    Returns:
        float: The requested numeric value.
    """

    return get_metric_value(metric_name_or_alias, year, company_name)


@_make_tool
def get_metric_values_for_years_tool(
    metric_name_or_alias: str,
    years: List[int],
    company_name: Optional[str] = None,
) -> Dict[int, float]:
    """Bulk helper that returns a mapping of year → value.

    Args:
        metric_name_or_alias (str): Canonical metric name or alias to resolve.
        years (List[int]): List of fiscal years to retrieve (e.g. [2007, 2008]).
        company_name (str, optional): Company whose data to fetch. If *None*, the default entity is used.

    Returns:
        Dict[int, float]: Dictionary where each key is a year and the value is the metric amount for that year.
    """

    return get_metric_values_for_years(metric_name_or_alias, years, company_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting numeric value.
        new_value (float): Ending numeric value.

    Returns:
        float: Percentage change (positive for increase, negative for decrease).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, round_to: int = 0) -> str:
    """Format a raw number as a percentage string.

    Args:
        value (float): Raw percentage value (e.g. -4.123).
        round_to (int, optional): Number of decimal places to round to before formatting. Defaults to ``0`` (nearest whole percent).

    Returns:
        str: Formatted percentage string including the sign and "%" symbol.
    """

    return format_percentage(value, round_to)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random finance-related aphorism (purely entertainment).

    Args:
        None

    Returns:
        str: A random quote.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*                                   
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_companies_tool,
    list_all_metric_aliases_tool,
    resolve_metric_alias_tool,
    get_metric_value_tool,
    get_metric_values_for_years_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_random_financial_quote_tool,
]
