"""tool_proxy.py

Expose the finance‐domain helper functions from *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can import and use them.

Each public function is a thin wrapper around the real implementation.  We
decorate the wrappers with `@_make_tool` from *smolagents* so that the library
can auto-generate JSON schemas for tool calling.
"""
from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# Domain logic (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_dim_id as _get_year_dim_id,
    get_metric_dim_id as _get_metric_dim_id,
    get_metric_amount as _get_metric_amount,
    get_metric_unit as _get_metric_unit,
    fetch_metric_amount_by_year as _fetch_metric_amount_by_year,
    subtract as _subtract,
    divide as _divide,
    multiply as _multiply,
    list_all_metric_names as _list_all_metric_names,
    get_goodwill_impairment_amount as _get_goodwill_impairment_amount,
)

# smolagents decorator
from smolagents.tools import tool as _make_tool

###############################################################################
#                             Tool wrappers                                   #
###############################################################################


@_make_tool
def get_year_dim_id(fiscal_year: int) -> int:  # noqa: D401
    """Return the surrogate key for the supplied fiscal year.

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g. ``2009``).

    Returns:
        int: Primary-key value from ``dim_year.year_id``.
    """

    return _get_year_dim_id(fiscal_year)


@_make_tool
def get_metric_dim_id(metric_name: str) -> int:  # noqa: D401
    """Return the surrogate key for a metric name.

    Args:
        metric_name (str): Exact value from ``dim_metric.metric_name``.

    Returns:
        int: Primary-key value from ``dim_metric.metric_id``.
    """

    return _get_metric_dim_id(metric_name)


@_make_tool
def get_metric_amount(year_id: int, metric_id: int) -> float:  # noqa: D401
    """Fetch the numeric amount stored for a (year_id, metric_id) pair.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.

    Returns:
        float: Value from ``fact_metric_value.amount``.
    """

    return _get_metric_amount(year_id, metric_id)


@_make_tool
def get_metric_unit(year_id: int, metric_id: int) -> str:  # noqa: D401
    """Return the unit string associated with a stored metric value.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.

    Returns:
        str: Unit string such as ``"USD_MILLION"``.
    """

    return _get_metric_unit(year_id, metric_id)


@_make_tool
def fetch_metric_amount_by_year(metric_name: str, fiscal_year: int) -> float:  # noqa: D401
    """Convenience wrapper combining the year & metric look-ups.

    Args:
        metric_name (str): Canonical metric identifier.
        fiscal_year (int): Four-digit fiscal year.

    Returns:
        float: Numeric amount for *metric_name* in *fiscal_year*.
    """

    return _fetch_metric_amount_by_year(metric_name, fiscal_year)


@_make_tool
def subtract(minuend: float, subtrahend: float) -> float:  # noqa: D401
    """Return *minuend − subtrahend*.

    Args:
        minuend (float): Value to subtract *subtrahend* from.
        subtrahend (float): Value that will be subtracted.

    Returns:
        float: The difference.
    """

    return _subtract(minuend, subtrahend)


@_make_tool
def divide(numerator: float, denominator: float) -> float:  # noqa: D401
    """Return *numerator / denominator*.

    Args:
        numerator (float): Dividend.
        denominator (float): Divisor (must be non-zero).

    Returns:
        float: Quotient of the division.
    """

    return _divide(numerator, denominator)


@_make_tool
def multiply(value: float, factor: float) -> float:  # noqa: D401
    """Multiply *value* by *factor*.

    Args:
        value (float): The base number.
        factor (float): Scaling factor.

    Returns:
        float: Product.
    """

    return _multiply(value, factor)


@_make_tool
def list_all_metric_names() -> List[str]:  # noqa: D401
    """Return all metric names stored in the system.

    Returns:
        List[str]: Alphabetically-sorted list of ``dim_metric.metric_name`` values.
    """

    return _list_all_metric_names()


@_make_tool
def get_goodwill_impairment_amount(fiscal_year: int) -> float:  # noqa: D401
    """Return goodwill-impairment amount (decoy information).

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g. ``2009``).

    Returns:
        float: Amount expressed in *thousands* of USD.
    """

    return _get_goodwill_impairment_amount(fiscal_year)


###############################################################################
#                             Public export                                   #
###############################################################################

TOOLS = [
    get_year_dim_id,
    get_metric_dim_id,
    get_metric_amount,
    get_metric_unit,
    fetch_metric_amount_by_year,
    subtract,
    divide,
    multiply,
    list_all_metric_names,
    get_goodwill_impairment_amount,
]
