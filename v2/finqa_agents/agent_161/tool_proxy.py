from __future__ import annotations

"""tool_proxy.py

Expose *smolagents*-compatible tool wrappers so that `agent_runner.py` can
import a single variable – `TOOLS` – containing every callable tool.
Each wrapper’s docstring must list **all** parameters and the return value so
that *smolagents* can autogenerate the JSON schema without errors.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions that implement the real business logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_statement_id,
    get_statement_total_amount,
    list_categories_in_statement,
    get_category_amount_within_statement,
    calculate_percentage,
    get_operating_metric,
    get_global_category_total,
)

###############################################################################
# 1.  Primary tools actually required to solve the task
###############################################################################


@_make_tool
def find_statement_id_tool(year: int, statement_type: str) -> Optional[int]:
    """Return the internal *statement_id* for a statement.

    Args:
        year: Fiscal year (e.g. ``2013``).
        statement_type: Statement label such as ``"reorganization"``.

    Returns:
        The numeric identifier for the statement or ``None`` if not found.
    """

    return find_statement_id(year, statement_type)


@_make_tool
def get_statement_total_amount_tool(statement_id: int) -> Optional[float]:
    """Fetch the *total_amount_millions* for the specified statement.

    Args:
        statement_id: Identifier obtained from :pyfunc:`find_statement_id_tool`.

    Returns:
        Total amount in millions of USD, or ``None`` if missing.
    """

    return get_statement_total_amount(statement_id)


@_make_tool
def list_categories_in_statement_tool(statement_id: int) -> List[str]:
    """List every cost category belonging to a statement.

    Args:
        statement_id: Identifier of the statement.

    Returns:
        A list of category names (strings).
    """

    return list_categories_in_statement(statement_id)


@_make_tool
def get_category_amount_within_statement_tool(
    statement_id: int, *, category_name: str
) -> Optional[float]:
    """Return the amount (in millions) for **category_name** inside the statement.

    Args:
        statement_id: Identifier of the statement.
        category_name: Human-readable label such as ``"professional fees"``.

    Returns:
        Amount in millions of USD, or ``None`` when the category is absent.
    """

    return get_category_amount_within_statement(statement_id, category_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:
    """Convert two numbers into a percentage string rounded to one decimal place.

    Args:
        part: Numerator of the fraction.
        whole: Denominator (must be non-zero).

    Returns:
        Percentage formatted like ``"7.5%"``.
    """

    return calculate_percentage(part, whole)

###############################################################################
# 2.  Supplementary / distraction tools – not needed for the optimal answer
###############################################################################


@_make_tool
def get_operating_metric_tool(year: int, metric_name: str) -> Optional[float]:
    """Fetch an operating metric (decoy tool).

    Args:
        year: Fiscal year (e.g. ``2013``).
        metric_name: Metric label such as ``"available_seat_miles"``.

    Returns:
        The metric value as a float, or ``None`` if the metric is unavailable.
    """

    return get_operating_metric(year, metric_name)


@_make_tool
def get_global_category_total_tool(year: int, category_name: str) -> Optional[float]:
    """Aggregate a category across *all* statement types (decoy tool).

    Args:
        year: Fiscal year.
        category_name: Category label (e.g. ``"professional fees"``).

    Returns:
        Aggregated amount in millions of USD, or ``None`` if absent.
    """

    return get_global_category_total(year, category_name)

###############################################################################
# 3.  Collection of tools that `agent_runner.py` will import
###############################################################################

TOOLS = [
    # Core helpers -----------------------------------------------------------
    find_statement_id_tool,
    get_statement_total_amount_tool,
    list_categories_in_statement_tool,
    get_category_amount_within_statement_tool,
    calculate_percentage_tool,
    # Decoy helpers ----------------------------------------------------------
    get_operating_metric_tool,
    get_global_category_total_tool,
]