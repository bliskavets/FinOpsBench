from __future__ import annotations

"""tool_proxy.py – exposes the augmented-finance helper functions as
smolagents-compatible tools that can be consumed by *agent_runner.py*.

The *only* public symbol expected by ``agent_runner.py`` is the list variable
``TOOLS`` containing the wrapped tool callables.  Each wrapped function **must**
have a docstring that documents every parameter so that *smolagents* can derive
its JSON schema.  A missing parameter description will raise a
``DocstringParsingException`` – this file therefore provides complete
Google-style ``Args`` / ``Returns`` sections for every tool.
"""

from typing import List, Dict, Any, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions that actually interact with the
# synthetic SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_name,
    list_metrics,
    get_metric_id,
    get_financial_data,
    get_unit_multiplier,
    convert_value_to_absolute,
    get_top_companies_by_net_income,
)

###############################################################################
#                              WRAPPED TOOLS                                  #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the legal names of all companies stored in the database.

    Args:
        None
    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def get_company_id_by_name_tool(official_name: str) -> int:
    """Look up a company’s internal identifier.

    Args:
        official_name: Exact legal name of the company as stored in the DB
            (e.g. "Hologic, Inc.").
    Returns:
        The integer primary-key corresponding to *official_name*.
    """

    return get_company_id_by_name(official_name)


@_make_tool
def list_metrics_tool(category: Optional[str] = None) -> List[str]:
    """List available metric names, optionally filtered by *category*.

    Args:
        category: Optional filter on ``metric.category`` (e.g. "money",
            "per_share"). Supply ``None`` to retrieve all metrics.
    Returns:
        An alphabetically-sorted list of metric names.
    """

    return list_metrics(category)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Retrieve the internal metric identifier for *metric_name*.

    Args:
        metric_name: Human-readable label of the metric (e.g. "net_income").
    Returns:
        Integer primary-key that uniquely identifies the metric within the
        database.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_financial_data_tool(company_id: int, year: int, metric_id: int) -> Dict[str, Any]:
    """Fetch a numeric fact (value + unit) for the specified coordinates.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year (e.g. 2007).
        metric_id: Internal metric identifier.
    Returns:
        A JSON-serialisable ``dict`` with keys ``value`` (float) and ``unit``
        (str).
    """

    value, unit = get_financial_data(company_id, year, metric_id)
    return {"value": value, "unit": unit}


@_make_tool
def get_unit_multiplier_tool(unit_name: str) -> float:
    """Return the multiplier that converts *unit_name* to absolute U.S. dollars.

    Args:
        unit_name: Symbolic unit label stored in the DB (e.g. "thousand_usd").
    Returns:
        A float multiplier – for example, ``1000.0`` for "thousand_usd".
    """

    return get_unit_multiplier(unit_name)


@_make_tool
def convert_value_to_absolute_tool(value: float, unit_name: str) -> float:
    """Convert *value* expressed in *unit_name* into absolute U.S. dollars.

    Args:
        value: Numeric amount stored in the DB.
        unit_name: Unit associated with *value* (e.g. "thousand_usd").
    Returns:
        The amount converted to whole U.S. dollars.
    """

    return convert_value_to_absolute(value, unit_name)


@_make_tool
def get_top_companies_by_net_income_tool(year: int, n: int = 3) -> List[Tuple[str, float]]:
    """Return the *n* companies with the highest net income for *year*.

    Args:
        year: Fiscal year of interest.
        n: Number of companies to return (default ``3``).
    Returns:
        A list of tuples ``(company_name, absolute_net_income_usd)`` sorted in
        descending order of income.
    """

    return get_top_companies_by_net_income(year, n)


###############################################################################
#                          AGGREGATED TOOL LIST                               #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_by_name_tool,
    list_metrics_tool,
    get_metric_id_tool,
    get_financial_data_tool,
    get_unit_multiplier_tool,
    convert_value_to_absolute_tool,
    get_top_companies_by_net_income_tool,
]
