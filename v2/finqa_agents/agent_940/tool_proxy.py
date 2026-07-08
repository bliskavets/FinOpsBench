from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
as *smolagents*-compatible Tool objects.  The ``agent_runner.py`` script imports
``TOOLS`` from this module to obtain the list of callable tools.
"""

from typing import List, Dict, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_equity_plan_categories,
    find_plan_ids_by_keyword,
    get_metrics_for_plan,
    get_metric_value,
    compute_issued_portion,
    # --- distraction helpers ------------------------------------------------
    get_average_stock_price,
    list_executives,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that *smolagents* can
# derive a JSON schema and handle the call/response cycle automatically.
###############################################################################


@_make_tool
def list_equity_plan_categories_tool() -> List[str]:
    """Return the names of **all** equity-plan categories stored in the DB.

    Args:
        None
    Returns:
        A list of equity-plan category names.
    """

    return list_equity_plan_categories()


@_make_tool
def find_plan_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Locate plan IDs whose *category* contains the supplied *keyword*.

    Args:
        keyword: Case-insensitive substring to search for within category names.
    Returns:
        A list of matching ``plan_id`` integers.
    """

    return find_plan_ids_by_keyword(keyword)


@_make_tool
def get_metrics_for_plan_tool(plan_id: int) -> Dict[str, float]:
    """Fetch **all** metric name/value pairs for the specified ``plan_id``.

    Args:
        plan_id: Internal identifier of the equity plan.
    Returns:
        Dictionary mapping metric names to their numeric values.
    """

    return get_metrics_for_plan(plan_id)


@_make_tool
def get_metric_value_tool(plan_id: int, metric: str) -> Optional[float]:
    """Return a *single* metric value (e.g. "issued", "remaining").

    Args:
        plan_id: Equity-plan identifier.
        metric: Name of the metric desired.
    Returns:
        Numeric value of the metric, or ``None`` if the metric is absent.
    """

    return get_metric_value(plan_id, metric)


@_make_tool
def compute_issued_portion_tool(issued: float, remaining: float) -> str:
    """Compute ``issued / (issued + remaining)`` as a percentage string.

    Args:
        issued: Number of securities already issued (or to be issued).
        remaining: Number still available for future issuance.
    Returns:
        Percentage rounded to one decimal place and suffixed with "%".
    """

    return compute_issued_portion(issued, remaining)


# ---------------------------- Distraction tools ----------------------------

@_make_tool
def get_average_stock_price_tool(start_date: str, end_date: str) -> float:
    """Return the average closing stock price between two ISO dates.

    This utility is *not required* for the core equity-plan task; it merely
    widens the tool space.

    Args:
        start_date: ISO start date (YYYY-MM-DD).
        end_date: ISO end date (YYYY-MM-DD).
    Returns:
        Average closing price, or 0.0 if no matching rows exist.
    """

    return get_average_stock_price(start_date, end_date)


@_make_tool
def list_executives_tool() -> List[Tuple[str, float]]:
    """List executives and their total compensation (decoy tool).

    Args:
        None
    Returns:
        A list of tuples ``(executive_name, total_compensation)``.
    """

    return list_executives()


###############################################################################
# Public export – the *exact* list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_equity_plan_categories_tool,
    find_plan_ids_by_keyword_tool,
    get_metrics_for_plan_tool,
    get_metric_value_tool,
    compute_issued_portion_tool,
    # Distraction tools (included for completeness)
    get_average_stock_price_tool,
    list_executives_tool,
]
