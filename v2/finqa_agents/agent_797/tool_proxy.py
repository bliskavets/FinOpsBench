from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the business-logic functions defined in *tools_augmented.py* as
smolagents-compatible **Tool** objects.  The evaluation harness imports the
symbol ``TOOLS`` from this module, therefore it **must** be present and contain
all wrapped tool callables.

The *smolagents* decorator ``@tool`` (here imported as ``_make_tool``) inspects
function annotations **and** the docstring in order to auto-generate the JSON
schema that LLMs use for tool calling.  Every parameter and the return value
therefore need to be documented explicitly.  Missing argument descriptions
raise a ``DocstringParsingException`` – this file carefully describes each one
so that schema generation succeeds.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions implemented in the domain-specific toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_report_ids,
    get_item_names_by_category,
    sum_items,
    get_debt_value,
    compute_total,
    compute_percentage,
    # Distractors (not actually required for the correct solution)
    list_macro_scenarios,
    get_fx_rate,
)

###############################################################################
# Core tools – **required** for solving the task
###############################################################################


@_make_tool
def list_report_ids_tool(year: int, period: Optional[str] = None) -> List[int]:
    """Return identifiers of regulatory reports for a specific year / period.

    Args:
        year (int): Four-digit fiscal year, e.g. ``2017``.
        period (Optional[str], optional): Period label such as ``"FY"`` or
            ``"12-31"``.  If *None* (default), all periods for the given year
            are returned.

    Returns:
        List[int]: List of ``report_id`` integers matching the criteria.
    """

    return list_report_ids(year, period)


@_make_tool
def get_item_names_by_category_tool(category: str = "Liquid Asset") -> List[str]:
    """Retrieve balance-sheet item names that belong to *category*.

    Args:
        category (str): High-level grouping such as ``"Liquid Asset"`` or
            ``"Non-Liquid Asset"``.  Defaults to ``"Liquid Asset"``.

    Returns:
        List[str]: All item names assigned to the requested *category*.
    """

    return get_item_names_by_category(category)


@_make_tool
def sum_items_tool(report_id: int, item_names: List[str]) -> float:
    """Sum the values of several balance-sheet items inside one report.

    Args:
        report_id (int): Identifier obtained from ``list_report_ids``.
        item_names (List[str]): Each entry is the *exact* item name to sum.

    Returns:
        float: Combined value of the requested items, **in billions USD**.
    """

    return sum_items(report_id, item_names)


@_make_tool
def get_debt_value_tool(report_id: int, debt_type: str) -> float:
    """Fetch the value of a particular debt type from a report.

    Args:
        report_id (int): Identifier of the report that contains the debt line.
        debt_type (str): Debt classification (e.g., ``"Senior"``,
            ``"Subordinated"``).

    Returns:
        float: Debt amount expressed in **billions USD**.
    """

    return get_debt_value(report_id, debt_type)


@_make_tool
def compute_total_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values (List[float]): Numeric values to add together.

    Returns:
        float: Sum of the input list.
    """

    return compute_total(values)


@_make_tool
def compute_percentage_tool(
    numerator: float,
    denominator: float,
    precision: int = 0,
) -> str:
    """Compute ``numerator / denominator × 100`` as a percentage string.

    Args:
        numerator (float): Dividend – must be in the same units as *denominator*.
        denominator (float): Divisor; cannot be zero.
        precision (int, optional): Decimal places to include. ``0`` (default)
            rounds to the nearest whole percent.

    Returns:
        str: Percentage formatted with a trailing ``"%"`` sign (e.g., ``"272%"``).
    """

    return compute_percentage(numerator, denominator, precision)

###############################################################################
# Supplementary / distraction tools – *not* required for the optimal answer
###############################################################################


@_make_tool
def list_macro_scenarios_tool() -> List[Tuple[int, str]]:
    """List all pre-populated macro-economic scenarios (distractor).

    Args:
        None

    Returns:
        List[Tuple[int, str]]: Tuples with ``(scenario_id, name)``.
    """

    return list_macro_scenarios()


@_make_tool
def get_fx_rate_tool(ccy: str, as_of_date: str) -> float:
    """Retrieve an FX rate to USD for the specified currency and date (distractor).

    Args:
        ccy (str): ISO currency code, case-insensitive (e.g., ``"EUR"``).
        as_of_date (str): ISO date in ``YYYY-MM-DD`` format.

    Returns:
        float: The FX rate (units of currency per 1 USD).
    """

    return get_fx_rate(ccy, as_of_date)

###############################################################################
# Public export – this symbol is imported by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    list_report_ids_tool,
    get_item_names_by_category_tool,
    sum_items_tool,
    get_debt_value_tool,
    compute_total_tool,
    compute_percentage_tool,
    # Extras (noise)
    list_macro_scenarios_tool,
    get_fx_rate_tool,
]
