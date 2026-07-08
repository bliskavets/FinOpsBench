from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helpers from *tools_augmented.py* as
smolagents-compatible tools.

Each original helper is wrapped with the ``@_make_tool`` decorator so that the
agent created in *agent_runner.py* can call them via the standard
function-calling interface.
"""

from typing import List

# Domain back-end helpers -----------------------------------------------------
from tools_augmented import (
    find_index_id,
    get_valuation_by_index_id,
    calculate_percentage_growth,
    list_indices_by_category,
    get_latest_available_valuation,
)

# Decorator supplied by the *smolagents* library ------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def find_index_id_tool(index_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for *index_name*.

    Args:
        index_name: Human-readable name of the index (case-insensitive).
    Returns:
        The primary-key (int) of the index inside the SQLite database.
    """

    return find_index_id(index_name)


@_make_tool
def get_valuation_by_index_id_tool(index_id: int, valuation_date: str) -> float:
    """Fetch the cumulative-return value for ``(index_id, valuation_date)``.

    Args:
        index_id: Identifier obtained from ``find_index_id_tool``.
        valuation_date: Date in "YYYY-MM-DD" format (e.g. "2012-12-31").
    Returns:
        The cumulative-return value (float) stored in the DB.
    """

    return get_valuation_by_index_id(index_id, valuation_date)


@_make_tool
def calculate_percentage_growth_tool(start_value: float, end_value: float) -> float:
    """Compute percentage growth between *start_value* and *end_value*.

    Formula: ``((end_value − start_value) / start_value) * 100``.

    Args:
        start_value: Value at the beginning of the period.
        end_value: Value at the end of the period.
    Returns:
        Percentage change expressed as a float (not rounded).
    """

    return calculate_percentage_growth(start_value, end_value)


# ---------------------------------------------------------------------------
# Supplementary / exploration helpers (not essential to the main task)
# ---------------------------------------------------------------------------


@_make_tool
def list_indices_by_category_tool(category: str) -> List[str]:
    """List every index that belongs to *category* (e.g., "crypto").

    Args:
        category: Category label (case-insensitive).
    Returns:
        A list of index names that fall under the provided category.
    """

    return list_indices_by_category(category)


@_make_tool
def get_latest_available_valuation_tool(index_name: str) -> float:
    """Return the most recent valuation recorded for *index_name*.

    Args:
        index_name: Human-readable name of the index.
    Returns:
        Latest valuation figure (float) in the DB.
    """

    return get_latest_available_valuation(index_name)


###############################################################################
# List of smolagents tools                                                     
###############################################################################

TOOLS = [
    find_index_id_tool,
    get_valuation_by_index_id_tool,
    calculate_percentage_growth_tool,
    list_indices_by_category_tool,      # optional / distractor
    get_latest_available_valuation_tool,  # optional / distractor
]
