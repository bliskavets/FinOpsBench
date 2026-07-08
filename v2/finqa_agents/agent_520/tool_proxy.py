from __future__ import annotations

"""tool_proxy.py
Expose all helper functions from tools_augmented.py as *smolagents* tools so
that agent_runner.py can import and use them.

Each wrapper fulfils three requirements:
1. It is decorated with @_make_tool so the library recognises it.
2. The docstring follows the format expected by *smolagents* – a short
   summary line, followed by an ``Args`` / ``Returns`` section that lists and
   describes **every** parameter.  Omitting a parameter description causes a
   DocstringParsingException, which is what we are fixing here.
3. The wrapper does nothing more than forward the call to the underlying
   helper in tools_augmented.py.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_report_id_by_date,
    get_category_id_by_name,
    get_num_options_millions,
    get_num_options_millions_by_labels,
    sum_num_options_across_categories,
    get_weighted_avg_exercise_price,
    get_aggregate_intrinsic_value,
    calculate_percentage,
)

###############################################################################
# Thin wrappers                                                               #
###############################################################################


@_make_tool
def get_report_id_by_date_tool(report_date: str) -> int:
    """Return the *report_id* surrogate key for the given reporting date.

    Args:
        report_date: ISO-formatted date string in the form ``YYYY-MM-DD``
            (for example ``"2015-12-26"``).

    Returns:
        Integer primary-key value that uniquely identifies the requested date
        in the *reports* table.
    """

    return get_report_id_by_date(report_date)


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Return the *category_id* surrogate key for a stock-option category.

    Args:
        category_name: Human-readable category label such as ``"vested"`` or
            ``"total"``.

    Returns:
        Integer primary-key value that uniquely identifies the requested
        category in the *categories* table.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_num_options_millions_tool(report_id: int, category_id: int) -> float:
    """Return *num_options_millions* for the specified report/category pair.

    Args:
        report_id: Surrogate key obtained via ``get_report_id_by_date``.
        category_id: Surrogate key obtained via ``get_category_id_by_name``.

    Returns:
        Number of options outstanding expressed in **millions of options**.
    """

    return get_num_options_millions(report_id, category_id)


@_make_tool
def get_num_options_millions_by_labels_tool(report_date: str, category_name: str) -> float:
    """Convenience wrapper that fetches *num_options_millions* using labels.

    Internally the tool resolves the report date and category label to their
    surrogate keys before querying the metric.

    Args:
        report_date: ISO date string (e.g. ``"2015-12-26"``).
        category_name: Category label (e.g. ``"vested"``).

    Returns:
        Number of options outstanding (millions) for the specified
        date/category.
    """

    return get_num_options_millions_by_labels(report_date, category_name)


@_make_tool
def sum_num_options_across_categories_tool(report_date: str, category_names: List[str]) -> float:
    """Sum *num_options_millions* across multiple categories for one date.

    Args:
        report_date: ISO date string identifying the reporting period.
        category_names: List of category labels whose option counts should be
            aggregated.

    Returns:
        Combined number of options (in millions) across the requested
        categories.
    """

    return sum_num_options_across_categories(report_date, category_names)


@_make_tool
def get_weighted_avg_exercise_price_tool(report_date: str, category_name: str) -> float:
    """Return the weighted-average exercise price for a category on a date.

    Args:
        report_date: ISO date string.
        category_name: Category label (e.g. ``"vested"``).

    Returns:
        Weighted-average exercise price expressed in USD.
    """

    return get_weighted_avg_exercise_price(report_date, category_name)


@_make_tool
def get_aggregate_intrinsic_value_tool(report_date: str, category_name: str) -> float:
    """Return the aggregate intrinsic value (in millions of USD).

    Args:
        report_date: ISO date string.
        category_name: Category label.

    Returns:
        Aggregate intrinsic value for the given date/category combination.
    """

    return get_aggregate_intrinsic_value(report_date, category_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Compute *numerator ÷ denominator* as a percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value (must be non-zero).
        rounding: Number of decimal places to round to; ``0`` means nearest
            whole percent.

    Returns:
        Percentage string such as ``"82%"`` or ``"82.5%"`` depending on the
        rounding argument.
    """

    return calculate_percentage(numerator, denominator, rounding)


###############################################################################
# List of tool objects consumed by agent_runner.py                            #
###############################################################################

TOOLS = [
    get_report_id_by_date_tool,
    get_category_id_by_name_tool,
    get_num_options_millions_tool,
    get_num_options_millions_by_labels_tool,
    sum_num_options_across_categories_tool,
    get_weighted_avg_exercise_price_tool,
    get_aggregate_intrinsic_value_tool,
    calculate_percentage_tool,
]