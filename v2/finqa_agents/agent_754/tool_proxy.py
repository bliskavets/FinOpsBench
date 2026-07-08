from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Wrap the helper functions located in *tools_augmented.py* with the
`@smolagents.tools.tool` decorator so they can be invoked by an LLM through
HuggingFace’s *smolagents* framework.  The wrapped callables are gathered into
`TOOLS`, the list that `agent_runner.py` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain helpers (no smolagents dependency)                        
# ---------------------------------------------------------------------------
from tools_augmented import (
    # Core – needed for the optimal reasoning path
    get_primary_company_name,
    get_company_id,
    list_metric_categories,
    list_metrics_for_company_in_category,
    get_metric_id,
    get_metric_value,
    get_year_range,
    compute_average,
    # Distractors – present but unnecessary
    list_executives,
    get_executive_compensation,
)

###############################################################################
# Core tools                                                                  #
###############################################################################

@_make_tool
def get_primary_company_name_tool() -> str:
    """Return the canonical name of the reporting company stored in the DB.

    Args:
    Returns:
        str: Official company name.
    """
    return get_primary_company_name()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        int: Primary-key identifier corresponding to *company_name*.
    """
    return get_company_id(company_name)


@_make_tool
def list_metric_categories_tool(company_id: int) -> List[str]:
    """List all metric category names available for a company.

    Args:
        company_id: Numeric company identifier returned by
            *get_company_id_tool*.

    Returns:
        List[str]: Sorted list of category names.
    """
    return list_metric_categories(company_id)


@_make_tool
def list_metrics_for_company_in_category_tool(company_id: int, category_name: str) -> List[str]:
    """List every metric name belonging to *category_name* for the company.

    Args:
        company_id: Numeric company identifier.
        category_name: One of the categories returned by
            *list_metric_categories_tool*.

    Returns:
        List[str]: Metric names contained in the specified category.
    """
    return list_metrics_for_company_in_category(company_id, category_name)


@_make_tool
def get_metric_id_tool(company_id: int, metric_name: str) -> int:
    """Return the unique identifier for a (company, metric) pair.

    Args:
        company_id: Numeric company identifier.
        metric_name: Exact metric name as stored in the database.

    Returns:
        int: Primary-key of the metric.
    """
    return get_metric_id(company_id, metric_name)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value of *metric_id* in a specific *year*.

    Args:
        metric_id: Metric identifier returned by *get_metric_id_tool*.
        year: Calendar year for which the value is requested (e.g., 2016).

    Returns:
        float: Stored numeric value.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def get_year_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive list of years from *start_year* to *end_year*.

    Args:
        start_year: First year in the range (≤ *end_year*).
        end_year: Last year in the range.

    Returns:
        List[int]: Consecutive years [start_year, …, end_year].
    """
    return get_year_range(start_year, end_year)


@_make_tool
def compute_average_tool(values: List[float], round_to: int = 2) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: Sequence of numeric values.
        round_to: Number of decimal places to round the result (default: 2).

    Returns:
        float: Rounded average of the supplied numbers.
    """
    return compute_average(values, round_to)

###############################################################################
# Distractor / ancillary tools                                                #
###############################################################################

@_make_tool
def list_executives_tool() -> List[int]:
    """Return the list of executive IDs present in the compensation table.

    Args:
    Returns:
        List[int]: Sorted list of executive identifiers.
    """
    return list_executives()


@_make_tool
def get_executive_compensation_tool(exec_id: int, year: int) -> float:
    """Return total (cash + stock) compensation for *exec_id* in *year*.

    Args:
        exec_id: Executive identifier returned by *list_executives_tool*.
        year: Calendar year of interest.

    Returns:
        float: Total compensation (millions of USD).
    """
    return get_executive_compensation(exec_id, year)

###############################################################################
# Public export                                                              #
###############################################################################

TOOLS = [
    # Core tools
    get_primary_company_name_tool,
    get_company_id_tool,
    list_metric_categories_tool,
    list_metrics_for_company_in_category_tool,
    get_metric_id_tool,
    get_metric_value_tool,
    get_year_range_tool,
    compute_average_tool,
    # Distractors
    list_executives_tool,
    get_executive_compensation_tool,
]