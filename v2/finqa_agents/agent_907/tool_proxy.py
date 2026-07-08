from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This module exposes *exactly* the same public utilities found in
``tools_augmented.py`` but wraps them with the ``@tool`` decorator from the
*smolagents* library so that an LLM-driven ``ToolCallingAgent`` (see
``agent_runner.py``) can invoke them at runtime.

Only thin wrappers are provided – all heavy-lifting lives in
``tools_augmented.py``.  The list named ``TOOLS`` is what
``agent_runner.py`` imports and passes to the agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    list_periods,
    get_period_id,
    get_obligation_amount,
    calculate_percentage,
    # ---------------------------------------------------------------------
    # Distractor helpers (not required to solve the main question but made
    # available so that the agent sees *every* public function.)
    # ---------------------------------------------------------------------
    list_suppliers,
    get_total_contract_value,
)

###############################################################################
# Core tools – actually useful for the task
###############################################################################

@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every obligation *category* name stored in the database.

    Returns:
        List[str]: Example – ``['lease obligations', 'long-term debt obligations', ...]``.
    """
    return list_obligation_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a category *name* into its internal numeric identifier.

    Args:
        category_name (str): One of the strings returned by
            :pyfunc:`list_obligation_categories_tool`.

    Returns:
        int: Primary-key corresponding to the given category.
    """
    return get_category_id(category_name)


@_make_tool
def list_periods_tool() -> List[str]:
    """Return all accounting *period* labels present in the database.

    Returns:
        List[str]: Example – ``['total', '2006', '2007', '2008', ...]``.
    """
    return list_periods()


@_make_tool
def get_period_id_tool(period_label: str) -> int:
    """Convert a period label (e.g. ``'2007'``) to its internal id.

    Args:
        period_label (str): A label produced by :pyfunc:`list_periods_tool`.

    Returns:
        int: Primary-key for the requested period.
    """
    return get_period_id(period_label)


@_make_tool
def get_obligation_amount_tool(category_id: int, period_id: int) -> float:
    """Fetch the monetary amount (in millions of USD) for a category/period pair.

    Args:
        category_id (int): Identifier obtained via :pyfunc:`get_category_id_tool`.
        period_id (int): Identifier obtained via :pyfunc:`get_period_id_tool`.

    Returns:
        float: Amount expressed in *millions* of dollars.
    """
    return get_obligation_amount(category_id, period_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Return ``part / whole`` formatted as a percentage string.

    Args:
        part (float): Numerator.
        whole (float): Denominator – must be non-zero.
        precision (int, optional): Digits after decimal point. Defaults to ``1``.

    Returns:
        str: Percentage with the requested precision, e.g. ``'30.3%'``.
    """
    return calculate_percentage(part, whole, precision)

###############################################################################
# Distractor tools – **not required** for the optimal reasoning path
###############################################################################

@_make_tool
def list_suppliers_tool() -> List[str]:
    """Return the names of suppliers stored in ancillary procurement tables.

    Returns:
        List[str]: Supplier names (irrelevant to the current finance task).
    """
    return list_suppliers()


@_make_tool
def get_total_contract_value_tool(supplier_name: str) -> float:
    """Return the aggregate contract value for a given supplier.

    Args:
        supplier_name (str): Name obtained via :pyfunc:`list_suppliers_tool`.

    Returns:
        float: Contract value in millions of USD.
    """
    return get_total_contract_value(supplier_name)

###############################################################################
# Public registry of all tools – this is what agent_runner.py imports
###############################################################################

TOOLS = [
    list_obligation_categories_tool,
    get_category_id_tool,
    list_periods_tool,
    get_period_id_tool,
    get_obligation_amount_tool,
    calculate_percentage_tool,
    # Distractors ----------------------------------------------------------
    list_suppliers_tool,
    get_total_contract_value_tool,
]
