from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific finance utilities as *smolagents* tools so that
`agent_runner.py` can import a single ``TOOLS`` list and run the agent with the
user’s own logic.

The wrapper pattern mirrors what you would normally write by hand: we import the
raw helper functions from ``tools_augmented.py``, decorate thin wrappers with
``@tool`` (aliased to ``_make_tool``) and then bundle those wrappers into the
``TOOLS`` list.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # smolagents decorator

# ---------------------------------------------------------------------------
# Source functions (real business logic) #####################################
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    search_metrics,
    get_metric_id,
    get_cash_flow_amount,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Decorated wrapper functions – exposed to the LLM ###########################
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the finance database.

    Returns:
        List[str]: Company names sorted alphabetically.
    """
    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve *company_name* (case-insensitive) to its numeric identifier.

    Args:
        company_name: Company name as it appears in the DB (case is ignored).
    Returns:
        Optional[int]: Internal company identifier or ``None`` if not found.
    """
    return get_company_id(company_name)


@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Return metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for within metric names.
    Returns:
        List[str]: Matching metric names ordered alphabetically.
    """
    return search_metrics(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Convert an *exact* metric name to its numeric identifier.

    Args:
        metric_name: Full metric name (case-insensitive match).
    Returns:
        Optional[int]: Metric identifier or ``None`` if absent.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_cash_flow_amount_tool(company_id: int, year: int, metric_id: int) -> Optional[int]:
    """Fetch the cash-flow amount (in millions) for a given company/year/metric.

    Args:
        company_id: Identifier obtained via ``get_company_id_tool``.
        year: Fiscal year of interest (e.g., 2013).
        metric_id: Identifier obtained via ``get_metric_id_tool``.
    Returns:
        Optional[int]: Amount in millions of USD, or ``None`` if missing.
    """
    return get_cash_flow_amount(company_id, year, metric_id)


@_make_tool
def calculate_percentage_change_tool(new_value: int, old_value: int) -> float:
    """Compute the percentage change between *new_value* and *old_value*.

    Args:
        new_value: The more recent value.
        old_value: The reference (older) value.
    Returns:
        float: ``(new_value − old_value) / old_value * 100``.
    """
    return calculate_percentage_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py ####################################
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    search_metrics_tool,
    get_metric_id_tool,
    get_cash_flow_amount_tool,
    calculate_percentage_change_tool,
]