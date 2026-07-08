from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the exact same public tool-surface that exists in
*tools_augmented.py* but re-exported through HuggingFace **smolagents**
`@tool` decorator so that *agent_runner.py* can pass them to the
`ToolCallingAgent`.

Usage from *agent_runner.py*::

    from tool_proxy import TOOLS  # list with smolagents.Tool objects

Nothing else is required here – `agent_runner.py` takes care of building the
LLM agent with this list.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions coming from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_id,
    list_metrics,
    find_metric_id,
    get_metric_amount_by_ids,
    compute_growth_rate,
    format_percentage,
    get_operating_expenses,  # distractor – but we still export it
)

###############################################################################
# 1.  Wrap every plain function with @tool so the LLM can call it.
#     The doc-string MUST enumerate arguments & return type for smolagents.
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies stored in the synthetic database.

    Returns:
        List[str]: Lexicographically-sorted company names.
    """
    return list_companies()


@_make_tool
def find_company_id_tool(name: str) -> int:
    """Look up the internal **company_id** for *name*.

    Args:
        name (str): Exact company name (e.g., "Goldman Sachs").

    Returns:
        int: Surrogate identifier used inside the database.
    """
    return find_company_id(name)


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return every metric name available in the dataset.

    Returns:
        List[str]: Metric names sorted alphabetically.
    """
    return list_metrics()


@_make_tool
def find_metric_id_tool(metric_name: str) -> int:
    """Look up the internal **metric_id** for *metric_name*.

    Args:
        metric_name (str): Name of the metric (e.g., "pre_tax_earnings").

    Returns:
        int: Surrogate identifier for the metric.
    """
    return find_metric_id(metric_name)


@_make_tool
def get_metric_amount_by_ids_tool(company_id: int, metric_id: int, year: int) -> float:
    """Retrieve the numeric value for the (company, metric, year) triple.

    Args:
        company_id (int): ID obtained via ``find_company_id``.
        metric_id (int): ID obtained via ``find_metric_id``.
        year (int): Calendar year (e.g., 2011).

    Returns:
        float: Amount expressed in millions of USD.
    """
    return get_metric_amount_by_ids(company_id, metric_id, year)


@_make_tool
def compute_growth_rate_tool(previous_year_value: float, current_year_value: float) -> float:
    """Compute year-on-year growth percentage.

    Args:
        previous_year_value (float): Figure for the earlier year.
        current_year_value  (float): Figure for the later year.

    Returns:
        float: Percentage growth (negative means decline).
    """
    return compute_growth_rate(previous_year_value, current_year_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string (e.g., "-34.7%").

    Args:
        value (float): Raw percentage value.
        decimals (int, optional): Number of decimal places to preserve. Defaults to 1.

    Returns:
        str: Human-readable percentage with trailing "%".
    """
    return format_percentage(value, decimals)


# 〖Distractor〗 – not needed for the target question but provided anyway.
@_make_tool
def get_operating_expenses_tool(company_name: str, year: int) -> float:
    """Return *operating expenses* for *company_name* in *year*.

    Args:
        company_name (str): Company name (exact match).
        year (int): Fiscal year.

    Returns:
        float: Operating expenses in millions of USD.
    """
    return get_operating_expenses(company_name, year)

###############################################################################
# 2.  Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    find_company_id_tool,
    list_metrics_tool,
    find_metric_id_tool,
    get_metric_amount_by_ids_tool,
    compute_growth_rate_tool,
    format_percentage_tool,
    get_operating_expenses_tool,  # optional distractor
]
