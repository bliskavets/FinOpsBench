from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the domain-specific helper functions in
`tools_augmented.py` as *smolagents*-compatible tools.  The list of wrapped
functions is exported as `TOOLS`, which is what `agent_runner.py` expects to
import.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py – we simply re-export it
# through the @_make_tool decorator so that smolagents can discover & invoke
# them via the function name.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names as _list_all_metric_names,
    get_metric_id as _get_metric_id,
    list_available_years as _list_available_years,
    get_metric_value_raw as _get_metric_value_raw,
    convert_unit_to_million as _convert_unit_to_million,
    convert_currency_to_usd as _convert_currency_to_usd,
    get_metric_value_in_millions_usd as _get_metric_value_in_millions_usd,
)

###############################################################################
# Wrapped tool functions (Google-style docstrings required by *smolagents*)
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return an alphabetically-sorted list of every metric label stored.

    Returns:
        A list containing all metric names present in the finance database.
    """

    return _list_all_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric ID corresponding to *metric_name*.

    Args:
        metric_name: The plain-text label of the metric (e.g., "rental_expense_net").

    Returns:
        The primary-key identifier used for this metric inside the database.
    """

    return _get_metric_id(metric_name)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """List all fiscal years for which *metric_name* has stored data.

    Args:
        metric_name: The metric whose available years you wish to inspect.

    Returns:
        A sorted list of 4-digit fiscal years.
    """

    return _list_available_years(metric_name)


@_make_tool
def get_metric_value_raw_tool(metric_name: str, year: int) -> Dict[str, Any]:
    """Retrieve the raw value/unit/currency triple for a metric & year.

    Args:
        metric_name: Target metric label.
        year: Fiscal year of interest (e.g., 2005).

    Returns:
        A dict with keys ``value`` (float), ``unit`` (str) and ``currency`` (str).
    """

    return _get_metric_value_raw(metric_name, year)


@_make_tool
def convert_unit_to_million_tool(value: float, unit: str) -> float:
    """Convert *value* expressed in *unit* to **millions** (no FX conversion).

    Args:
        value: The numeric amount to convert.
        unit: Original measurement unit – one of ``"thousand"``, ``"million"`` or ``"billion"``.

    Returns:
        The equivalent amount expressed in *millions* of the reporting currency.
    """

    return _convert_unit_to_million(value, unit)


@_make_tool
def convert_currency_to_usd_tool(value: float, currency: str, year: int) -> float:
    """Convert *value* (in millions) from *currency* to USD.

    Args:
        value: Amount expressed in millions of the *input* currency.
        currency: ISO-4217 currency code (e.g., "EUR").
        year: Fiscal year whose average FX rate should be used.

    Returns:
        Equivalent amount expressed in millions of USD.
    """

    return _convert_currency_to_usd(value, currency, year)


@_make_tool
def get_metric_value_in_millions_usd_tool(metric_name: str, year: int) -> float:
    """Return the metric value in *millions of USD* (unit & FX adjusted).

    Args:
        metric_name: Metric label to retrieve.
        year: Fiscal year of interest.

    Returns:
        The finalized value expressed in millions of USD.
    """

    return _get_metric_value_in_millions_usd(metric_name, year)


# ---------------------------------------------------------------------------
# Aggregate all exported tools into the list that agent_runner.py imports.
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metric_names_tool,
    get_metric_id_tool,
    list_available_years_tool,
    get_metric_value_raw_tool,
    convert_unit_to_million_tool,
    convert_currency_to_usd_tool,
    get_metric_value_in_millions_usd_tool,
]