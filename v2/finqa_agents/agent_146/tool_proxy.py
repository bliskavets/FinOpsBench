from __future__ import annotations

"""tool_proxy.py

This module exposes a **flat list of smol-agents compatible Tool objects**
that mirror every public utility found in *tools_augmented.py*.

The runner script (agent_runner.py) simply does:

    from tool_proxy import TOOLS

…therefore we must guarantee that `TOOLS` is an *ordered* list of objects
produced by the `@tool` decorator shipped with *smolagents*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions – imported from the original toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    fetch_capital_value,
    calculate_percentage_change,
    list_available_metrics,
    get_metric_description,
    get_currency_rate,
    convert_usd_to_currency,
    list_adjustments,
)

###############################################################################
# Mandatory tools – required to solve the core task                           #
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal *metric_id* associated with *metric_name*.

    Args:
        metric_name: Human-readable metric name, e.g. ``"tier_1_capital"``.

    Returns:
        Integer primary key used inside the ``metrics`` table.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_capital_value_tool(metric_id: int, year: int) -> float:
    """Fetch the amount (USD millions) for *metric_id* in *year*.

    Args:
        metric_id: Primary-key from the ``metrics`` table.
        year: Calendar year (e.g. ``2013``).

    Returns:
        Numeric value expressed in millions of U.S. dollars.
    """

    return fetch_capital_value(metric_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        old_value: Baseline value.
        new_value: New value being compared.

    Returns:
        Percentage change (positive for growth, negative for decline).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplemental / distraction tools – not strictly needed for the answer       #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name present in the finance database.

    Args:
    Returns:
        Lexicographically sorted list of metric names.
    """

    return list_available_metrics()


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Fetch the stored description for *metric_name* (may be empty).

    Args:
        metric_name: Name of the metric whose description is desired.

    Returns:
        Free-text description string.
    """

    return get_metric_description(metric_name)


@_make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Return the USD→*currency* exchange rate for the specified *year*.

    Args:
        year: Four-digit calendar year.
        currency: ISO 4217 currency code (e.g. ``"EUR"``).

    Returns:
        Historical FX rate.
    """

    return get_currency_rate(year, currency)


@_make_tool
def convert_usd_to_currency_tool(amount_millions: float, year: int, currency: str) -> float:
    """Convert a USD amount (in millions) into the target *currency*.

    Args:
        amount_millions: Amount in millions of USD.
        year: Calendar year whose FX rate should be used.
        currency: ISO 4217 currency code of the destination currency.

    Returns:
        Equivalent amount expressed in the target currency.
    """

    return convert_usd_to_currency(amount_millions, year, currency)


@_make_tool
def list_adjustments_tool(metric_name: str, year: int) -> List[float]:
    """Return any adjustment amounts for *metric_name* in *year*.

    Args:
        metric_name: Human-readable metric name.
        year: Calendar year.

    Returns:
        List of adjustment figures (empty if none recorded).
    """

    return list_adjustments(metric_name, year)

# ---------------------------------------------------------------------------
# Public export: the ordered list of tool objects consumable by smol-agents  
# ---------------------------------------------------------------------------

TOOLS = [
    get_metric_id_tool,
    fetch_capital_value_tool,
    calculate_percentage_change_tool,
    # ---- optional extras ----
    list_available_metrics_tool,
    get_metric_description_tool,
    get_currency_rate_tool,
    convert_usd_to_currency_tool,
    list_adjustments_tool,
]
