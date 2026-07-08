from __future__ import annotations

"""tool_proxy.py
=================
Expose the *exact* same helpers found in ``tools_augmented.py`` as
smolagents-compatible tools.  Each helper is wrapped with the
``@smolagents.tools.tool`` decorator so that JSON schemas are generated
automatically when the LLM agent is built in *agent_runner.py*.

The public symbol that matters to the runner is ``TOOLS`` – a list of the
wrapped callables.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain helpers (business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_canonical_years,
    resolve_year_id,
    list_expense_categories,
    get_category_percentage,
    get_fuel_expense,
    compute_total_operating_expenses,
    get_misc_operational_metrics,
    get_average_fuel_price,
)

################################################################################
#                             Tool wrappers                                    #
################################################################################

@_make_tool
def list_canonical_years_tool() -> List[int]:
    """Return every calendar year stored in the internal finance database."""

    return list_canonical_years()


@_make_tool
def resolve_year_id_tool(canonical_year: int) -> str:
    """Convert a plain *canonical* year (e.g. ``2013``) to the opaque
    ``year_id`` string used internally by other tables.

    Args:
        canonical_year: Calendar year such as ``2013``.

    Returns:
        Internal identifier like ``"2013 ( a )"``.
    """

    return resolve_year_id(canonical_year)


@_make_tool
def list_expense_categories_tool(year_id: str) -> List[str]:
    """List all operating-expense categories tracked for *year_id*.

    Args:
        year_id: Identifier obtained from :pyfunc:`resolve_year_id_tool`.

    Returns:
        List of category names, e.g. ``["Fuel", "Salaries", ...]``.
    """

    return list_expense_categories(year_id)


@_make_tool
def get_category_percentage_tool(year_id: str, category: str) -> float:
    """Return the share (*percent*) that *category* represents of total
    operating expenses for the specified *year_id*.

    Args:
        year_id: Internal year identifier.
        category: Expense category name (case-sensitive).

    Returns:
        Percentage figure, e.g. ``35.4`` for **35.4 %**.
    """

    return get_category_percentage(year_id, category)


@_make_tool
def get_fuel_expense_tool(year_id: str) -> float:
    """Return aircraft fuel expense for *year_id* in **millions USD**.

    Args:
        year_id: Internal year identifier.

    Returns:
        Fuel expense (float, millions of USD).
    """

    return get_fuel_expense(year_id)


@_make_tool
def compute_total_operating_expenses_tool(cost: float, pct_share: float) -> int:
    """Compute total operating expenses when a component *cost* and its
    percentage share are known.

    Args:
        cost: Component cost in millions USD.
        pct_share: Percentage that *cost* represents of the total (e.g. ``35.4``).

    Returns:
        Total operating expenses rounded to the nearest million (integer).
    """

    return compute_total_operating_expenses(cost, pct_share)


# -------------------------- Supplementary / decoy tools -----------------------

@_make_tool
def get_misc_operational_metrics_tool(year_id: str) -> Dict[str, float]:
    """Return miscellaneous operational KPIs for *year_id*.

    Args:
        year_id: Internal year identifier.

    Returns:
        Mapping from metric name to metric value.  *Not required* for the
        core financial calculation but provided for completeness.
    """

    return get_misc_operational_metrics(year_id)


@_make_tool
def get_average_fuel_price_tool(year_id: str) -> float:
    """Return the average jet-fuel price per gallon for *year_id* (USD/gal).

    Args:
        year_id: Internal year identifier.

    Returns:
        Average price (float).  Mostly a distraction.
    """

    return get_average_fuel_price(year_id)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_canonical_years_tool,
    resolve_year_id_tool,
    list_expense_categories_tool,
    get_category_percentage_tool,
    get_fuel_expense_tool,
    compute_total_operating_expenses_tool,
    get_misc_operational_metrics_tool,
    get_average_fuel_price_tool,
]
