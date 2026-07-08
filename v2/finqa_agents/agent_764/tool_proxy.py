"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in `tools_augmented.py`
through the `smolagents` tool interface so that `agent_runner.py` can wire
them into a ToolCallingAgent.

The concrete Python callables wrapped here are **exactly** the ones defined
in `tools_augmented.py`.  Each is decorated with `@_make_tool` from
`smolagents.tools`, which generates the JSON schema required by the
smolagents runtime.  A single list – `TOOLS` – collects all decorated
wrappers and is what `agent_runner.py` imports.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_companies,
    get_company_id,
    list_available_metrics,
    get_metric_id,
    fetch_metric_value,
    compute_difference,
    calculate_average_metric,
)

###############################################################################
# Wrappers – one per underlying helper                                        #
###############################################################################

@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return all company names present in the database.

    Returns:
        List[str]: A lexicographically sorted list of company names.
    """
    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Exact, case-sensitive company name.

    Returns:
        int: The corresponding ``company_id``.
    """
    return get_company_id(company_name)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names stored in the liquidity database.

    Returns:
        List[str]: A lexicographically sorted list of metric names.
    """
    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name into its internal numeric identifier.

    Args:
        metric_name (str): Textual name of the metric (e.g., "cash and equivalents").

    Returns:
        int: The corresponding ``metric_id``.
    """
    return get_metric_id(metric_name)


@_make_tool
def fetch_metric_value_tool(company_id: int, metric_id: int, fiscal_year: int) -> int:
    """Fetch the stored value for a (company, metric, year) triple.

    Args:
        company_id (int): Internal identifier of the company.
        metric_id (int): Internal identifier of the metric.
        fiscal_year (int): Four-digit fiscal year (e.g., 2016).

    Returns:
        int: The value expressed in *thousands* of US dollars.
    """
    return fetch_metric_value(company_id, metric_id, fiscal_year)


@_make_tool
def compute_difference_tool(newer_value: int, older_value: int) -> int:
    """Return the simple arithmetic difference ``newer_value − older_value``.

    Args:
        newer_value (int): Figure for the more recent period.
        older_value (int): Figure for the earlier period.

    Returns:
        int: The computed change.
    """
    return compute_difference(newer_value, older_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction helper – not needed for the optimal reasoning
# ---------------------------------------------------------------------------

@_make_tool
def calculate_average_metric_tool(
    company_id: int,
    metric_id: int,
    start_year: int,
    end_year: int,
) -> float:
    """Calculate the average of a metric over an inclusive range of years.

    Args:
        company_id (int): Internal identifier for the company.
        metric_id (int): Internal identifier for the metric.
        start_year (int): First fiscal year in the averaging window.
        end_year (int): Last fiscal year in the averaging window.

    Returns:
        float: Mean value over the period (thousands of USD).
    """
    return calculate_average_metric(company_id, metric_id, start_year, end_year)


###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    list_available_companies_tool,
    get_company_id_tool,
    list_available_metrics_tool,
    get_metric_id_tool,
    fetch_metric_value_tool,
    compute_difference_tool,
    calculate_average_metric_tool,  # distractor
]

__all__ = ["TOOLS"]
