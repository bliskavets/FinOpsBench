from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions from *tools_augmented.py* as
callable tools for HuggingFace's **smolagents** framework.  The
`agent_runner.py` script simply executes

    from tool_proxy import TOOLS

so we (re)export a list called `TOOLS` that contains the wrapped
functions.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually touch the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_metric_source,
    get_cashflow_amount,
    get_reconciliation_amount,
    calculate_percentage,
    list_all_metric_names,
    get_capital_expenditure,
)

###############################################################################
# Wrap helpers with the @tool decorator so the LLM can call them               #
###############################################################################

@_make_tool
def lookup_metric_source_tool(logical_metric: str) -> Tuple[str, str]:
    """Return the storage location (table, key) for a logical metric.

    Args:
        logical_metric: Human-readable metric name (e.g. "cash from operations").

    Returns:
        A tuple ``(table_name, key)`` indicating where the figure is stored.
    """

    return lookup_metric_source(logical_metric)


@_make_tool
def get_cashflow_amount_tool(year: int, category: str) -> float:
    """Fetch a cash-flow amount (in millions of USD).

    Args:
        year: Fiscal year (e.g. 2018).
        category: Cash-flow category such as "operations".

    Returns:
        Amount in millions of USD for the specified year and category.
    """

    return get_cashflow_amount(year, category)


@_make_tool
def get_reconciliation_amount_tool(year: int, item_name: str) -> float:
    """Fetch a reconciliation amount (in millions of USD).

    Args:
        year: Fiscal year (e.g. 2018).
        item_name: Reconciliation item name such as "non cash items".

    Returns:
        Amount in millions of USD for the requested year and item.
    """

    return get_reconciliation_amount(year, item_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 0) -> str:
    """Convert a fraction into a percentage string.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator (must not be zero).
        decimals: Number of decimal places to round to (default **0**).

    Returns:
        Percentage string such as "12%" or "12.3%".
    """

    return calculate_percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distraction tools – not necessary for the optimal answer    #
###############################################################################

@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every logical metric name known to the metric-mapping table.

    Returns:
        A list of metric names (strings). May include irrelevant ones.
    """

    return list_all_metric_names()


@_make_tool
def get_capital_expenditure_tool(year: int) -> float:
    """Return capital expenditures for the specified year (in millions).

    Args:
        year: Fiscal year of interest (e.g. 2018).

    Returns:
        Capital expenditure amount in millions of USD.
    """

    return get_capital_expenditure(year)

# ---------------------------------------------------------------------------
# Collect all the wrapped callables into the list expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    lookup_metric_source_tool,
    get_cashflow_amount_tool,
    get_reconciliation_amount_tool,
    calculate_percentage_tool,
    list_all_metric_names_tool,
    get_capital_expenditure_tool,
]
