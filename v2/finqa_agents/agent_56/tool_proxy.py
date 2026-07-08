from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every database-helper function in *tools_augmented.py* as a
HuggingFace *smolagents* Tool.  The public surface that
`agent_runner.py` consumes is the list variable ``TOOLS``.

Each wrapper **must** have a properly-formatted Google-style docstring so
that *smolagents* can parse the argument / return-value schema via
reflection.  (If a parameter is missing from the ``Args:`` section the
library raises a ``DocstringParsingException`` – exactly what happened
in the traceback we are fixing.)
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_subcategories_for_category,
    get_income_category_id,
    get_income_amount,
    sum_numbers,
    # Distraction helpers – intentionally irrelevant to the gold path
    list_risk_metrics,
    get_risk_metric_value,
)

###############################################################################
# Core tools required to answer the target question                           #
###############################################################################


@_make_tool
def list_subcategories_for_category_tool(category: str) -> List[str]:
    """Return all sub-categories available for a high-level income *category*.

    Args:
        category: Broad bucket such as ``"noninterest"`` or ``"interest"``.

    Returns:
        Alphabetically-sorted list of sub-category names for ``category``.
    """

    return list_subcategories_for_category(category)


@_make_tool
def get_income_category_id_tool(category: str, subcategory: str) -> int:
    """Resolve the surrogate ``category_id`` for a *(category, subcategory)* pair.

    Args:
        category: High-level bucket (e.g. ``"noninterest"``).
        subcategory: Finer-grain label that belongs to *category* (e.g. ``"total"``).

    Returns:
        Integer primary-key ``category_id`` that uniquely identifies the pair.
    """

    return get_income_category_id(category, subcategory)


@_make_tool
def get_income_amount_tool(category_id: int, fiscal_year: int) -> int:
    """Fetch the amount (*millions of USD*) for ``category_id`` in ``fiscal_year``.

    Args:
        category_id: Identifier obtained from :pyfunc:`get_income_category_id_tool`.
        fiscal_year: Four-digit fiscal year (e.g., ``2013``).

    Returns:
        Integer amount expressed in millions of dollars.
    """

    return get_income_amount(category_id, fiscal_year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of ``numbers``.

    Args:
        numbers: List of integers to be added.

    Returns:
        The sum of all integers in ``numbers``.
    """

    return sum_numbers(numbers)

###############################################################################
# Distraction / auxiliary tools – not needed for the optimal solution        #
###############################################################################


@_make_tool
def list_risk_metrics_tool() -> List[str]:
    """List distinct risk-metric names present in the synthetic database.

    Args:
        None

    Returns:
        List of risk-metric identifiers (e.g., ``"VaR"``, ``"CET1"``).
    """

    return list_risk_metrics()


@_make_tool
def get_risk_metric_value_tool(metric_name: str, fiscal_year: int) -> float:
    """Retrieve a specific risk-metric value – purely ancillary / distractor.

    Args:
        metric_name: Name of the risk metric (must exist in the DB).
        fiscal_year: Four-digit year for which to fetch the metric value.

    Returns:
        The metric value as a floating-point number.
    """

    return get_risk_metric_value(metric_name, fiscal_year)

###############################################################################
# Publicly exported tool list                                                #
###############################################################################

TOOLS = [
    list_subcategories_for_category_tool,
    get_income_category_id_tool,
    get_income_amount_tool,
    sum_numbers_tool,
    # Distractions
    list_risk_metrics_tool,
    get_risk_metric_value_tool,
]
