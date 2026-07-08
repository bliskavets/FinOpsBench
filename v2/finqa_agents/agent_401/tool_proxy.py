from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the low-level helper functions defined in *tools_augmented.py* as
*smolagents*-compatible tools.  The *agent_runner.py* script simply imports
``TOOLS`` from this module and passes it to a ``ToolCallingAgent``.
"""

from typing import List, Tuple, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that interface with the synthetic database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units as _list_business_units,
    get_business_unit_details as _get_business_unit_details,
    list_metric_names as _list_metric_names,
    get_metric_info as _get_metric_info,
    fetch_financial_fact as _fetch_financial_fact,
    convert_to_usd as _convert_to_usd,
    compute_ratio as _compute_ratio,
    get_random_comment_on_fact as _get_random_comment_on_fact,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################

@_make_tool
def list_business_units_tool() -> List[str]:
    """Return every business-unit name stored in the analytics database.

    Returns:
        List of canonical business-unit names (alphabetically sorted).
    """
    return _list_business_units()


@_make_tool
def get_business_unit_details_tool(keyword: str) -> List[Tuple[int, str, str, str]]:
    """Fuzzy-search business units whose *name* contains ``keyword``.

    Args:
        keyword: Case-insensitive substring used to filter business-unit names.

    Returns:
        A list of tuples ``(id, name, region, segment)`` matching the search.
    """
    return _get_business_unit_details(keyword)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """List all canonical metric names available in the dataset.

    Returns:
        List of metric names.
    """
    return _list_metric_names()


@_make_tool
def get_metric_info_tool(keyword: str) -> List[Tuple[int, str, str]]:
    """Fuzzy-search metrics whose *name* contains ``keyword`` (case-insensitive).

    Args:
        keyword: Substring for metric name search.

    Returns:
        Tuples ``(id, name, category)`` describing matching metrics.
    """
    return _get_metric_info(keyword)


@_make_tool
def fetch_financial_fact_tool(business_unit_id: int, metric_id: int, year: int) -> Dict[str, Any]:
    """Retrieve a single financial fact from the DB.

    Args:
        business_unit_id: Identifier of the business unit.
        metric_id:        Identifier of the metric.
        year:             Fiscal year (e.g., 2008).

    Returns:
        Dict with keys ``id, value_million, currency``.
    """
    return _fetch_financial_fact(business_unit_id, metric_id, year)


@_make_tool
def convert_to_usd_tool(value: float, currency: str, year: int) -> float:
    """Convert *value* from *currency* to USD using the year-specific FX rate.

    Args:
        value:    Monetary amount to convert (same units preserved).
        currency: ISO currency code of ``value`` (e.g., "EUR").
        year:     Fiscal year – selects the FX rate.

    Returns:
        Amount expressed in USD.
    """
    return _convert_to_usd(value, currency, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *decimals* places.

    Args:
        numerator:   Value in the numerator.
        denominator: Value in the denominator (must be non-zero).
        decimals:    Number of decimal places to round to (default 2).

    Returns:
        The rounded ratio.
    """
    return _compute_ratio(numerator, denominator, decimals)


@_make_tool
def get_random_comment_on_fact_tool(fact_id: int) -> str:
    """Retrieve a comment (if any) attached to ``fact_id`` – informational only.

    Args:
        fact_id: Identifier of the financial fact.

    Returns:
        Comment string or an empty string if no comment exists.
    """
    return _get_random_comment_on_fact(fact_id)


# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_business_units_tool,
    get_business_unit_details_tool,
    list_metric_names_tool,
    get_metric_info_tool,
    fetch_financial_fact_tool,
    convert_to_usd_tool,
    compute_ratio_tool,
    get_random_comment_on_fact_tool,
]
