from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Glue-layer that re-exports every *public* helper from ``tools_augmented.py`` as
HuggingFace *smolagents* tools.

Each wrapper is decorated with ``@smolagents.tools.tool`` so that the
``ToolCallingAgent`` in *agent_runner.py* can discover and invoke the
functions at run-time.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions that actually query the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_components_by_category,
    get_component_balance,
    get_balances_by_category,
    get_reported_aoci,
    get_unrecognized_pension_items,
    calculate_total_balance,
    get_random_metric,
)

# ---------------------------------------------------------------------------
# 1. Category / component discovery helpers
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return a lexicographically-sorted list of every component category.

    Args:
        None

    Returns:
        A list of category names, sorted A→Z (case-insensitive).
    """

    return list_all_categories()


@_make_tool
def list_components_by_category_tool(category_name: str) -> List[str]:
    """Return all component names belonging to a specific category.

    Args:
        category_name: The *case-insensitive* name of the category whose
            components you want to list.  Example: ``"Pension related"``.

    Returns:
        A list of component names that sit inside ``category_name`` sorted
        alphabetically.
    """

    return list_components_by_category(category_name)


# ---------------------------------------------------------------------------
# 2. Balance retrieval helpers
# ---------------------------------------------------------------------------


@_make_tool
def get_component_balance_tool(component_name: str, year: int) -> float:
    """Return the reported balance for an individual component in a given year.

    Args:
        component_name: The exact component name as it appears in the filings –
            matching is case-insensitive.
        year: Fiscal year of interest, e.g., ``2008``.

    Returns:
        The balance expressed in *millions* of the reporting currency.
    """

    return get_component_balance(component_name, year)


@_make_tool
def get_balances_by_category_tool(category_name: str, year: int) -> Dict[str, float]:
    """Return a mapping of *all* component balances for a category in ``year``.

    Args:
        category_name: Name of the category to query (case-insensitive).
        year: Fiscal year, e.g., ``2008``.

    Returns:
        A ``dict`` mapping ``component_name → balance_in_millions``.
    """

    return get_balances_by_category(category_name, year)


@_make_tool
def get_reported_aoci_tool(year: int) -> float:
    """Fetch the *reported* accumulated other comprehensive income (AOCI).

    Args:
        year: Fiscal year for which to retrieve the AOCI figure.

    Returns:
        The AOCI balance in millions.
    """

    return get_reported_aoci(year)


@_make_tool
def get_unrecognized_pension_items_tool(year: int) -> Dict[str, float]:
    """Get the individual unrecognized pension-related balances for ``year``.

    Args:
        year: Fiscal year, e.g., ``2008``.

    Returns:
        A ``dict`` mapping each *unrecognized* pension component name to its
        balance (millions).
    """

    return get_unrecognized_pension_items(year)


# ---------------------------------------------------------------------------
# 3. Arithmetic helper
# ---------------------------------------------------------------------------


@_make_tool
def calculate_total_balance_tool(component_names: List[str], year: int) -> float:
    """Sum the balances for all ``component_names`` in a given fiscal year.

    Args:
        component_names: A list of component names whose balances should be
            aggregated.
        year: Fiscal year, e.g., ``2008``.

    Returns:
        The total balance (in millions) obtained by summing each listed
        component's balance for the specified year.
    """

    return calculate_total_balance(component_names, year)


# ---------------------------------------------------------------------------
# 4. Distractor / miscellaneous helper
# ---------------------------------------------------------------------------


@_make_tool
def get_random_metric_tool() -> float:
    """Return an irrelevant constant – included purely as noise.

    Args:
        None

    Returns:
        A floating-point constant with no analytical value.
    """

    return get_random_metric()


# ---------------------------------------------------------------------------
# Export list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    list_components_by_category_tool,
    get_component_balance_tool,
    get_balances_by_category_tool,
    get_reported_aoci_tool,
    get_unrecognized_pension_items_tool,
    calculate_total_balance_tool,
    get_random_metric_tool,
]
