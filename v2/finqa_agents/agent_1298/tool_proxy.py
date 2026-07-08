from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers that live in *tools_augmented.py* as *smolagents* tools so
that `agent_runner.py` can import them.  The only public artifact is the list
variable ``TOOLS`` which the runner expects.

Every tool *MUST* have a docstring that contains an "Args:" section describing
all parameters (this is required by *smolagents* so it can auto-generate the
JSON schema that powers function-calling in OpenAI models).  We therefore make
sure every wrapper below follows that convention strictly.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_sources,
    list_sources_by_category,
    get_dividends_for_year,
    filter_dividend_by_source,
    calculate_ratio,
    calculate_average,
    get_total_dividends_for_year,
)

###############################################################################
# ℹ️  Wrapper utilities                                                       #
###############################################################################


@_make_tool
def list_all_sources_tool() -> List[str]:
    """Return the *names* of every dividend source present in the database.

    Args:
        None

    Returns:
        A list with the textual names (``str``) of all sources sorted
        alphabetically.
    """

    return list_all_sources()


@_make_tool
def list_sources_by_category_tool(category: str) -> List[str]:  # type: ignore[valid-type]
    """Return the sources whose *category* attribute matches ``category``.

    Args:
        category: The grouping label assigned to a source (e.g. ``"related_party"``).

    Returns:
        A list of source names (``str``) that belong to the requested category,
        sorted alphabetically.
    """

    return list_sources_by_category(category)


@_make_tool
def get_dividends_for_year_tool(year: int) -> List[Dict[str, float]]:  # type: ignore[valid-type]
    """Return **all** dividend records that belong to ``year``.

    Args:
        year: Fiscal year of interest (for example ``2002``).

    Returns:
        A list where every element has the structure
        ``{"source": str, "amount": float}``.  The *amount* values are
        expressed in millions of USD.
    """

    return get_dividends_for_year(year)


@_make_tool
def filter_dividend_by_source_tool(
    dividends_list: List[Dict[str, float]],
    source_name: str,
) -> float:  # type: ignore[valid-type]
    """Extract the dividend amount for ``source_name`` from ``dividends_list``.

    Args:
        dividends_list: The list as produced by ``get_dividends_for_year_tool``.
        source_name:    The source whose dividend figure we want to isolate
                         (comparison is case-insensitive).

    Returns:
        The dividend amount (``float`` – millions of USD) corresponding to
        ``source_name``.
    """

    return filter_dividend_by_source(dividends_list, source_name)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 1) -> float:
    """Divide ``numerator`` by ``denominator`` and round the result.

    Args:
        numerator:   Value that forms the numerator of the ratio.
        denominator: Value that forms the denominator of the ratio.
        precision:   Number of decimal places to round to (default ``1``).

    Returns:
        The resulting ratio rounded to ``precision`` decimal places.
    """

    return calculate_ratio(numerator, denominator, precision=precision)


@_make_tool
def calculate_average_tool(values: List[float], precision: int = 2) -> float:  # type: ignore[valid-type]
    """Return the arithmetic mean of ``values`` rounded to ``precision`` decimals.

    Args:
        values:    Sequence of numeric values to average.
        precision: Number of decimal places for rounding (default ``2``).

    Returns:
        The average of *values* rounded to the requested precision.
    """

    return calculate_average(values, precision=precision)


@_make_tool
def get_total_dividends_for_year_tool(year: int) -> float:
    """Return the aggregate of all dividend amounts recorded for ``year``.

    Args:
        year: Fiscal year whose total dividends we wish to compute.

    Returns:
        Total dividends (``float`` – millions of USD) for the specified year.
    """

    return get_total_dividends_for_year(year)


###############################################################################
# 🛠️  Public export – this is what `agent_runner.py` imports                  #
###############################################################################

TOOLS = [
    list_all_sources_tool,
    list_sources_by_category_tool,
    get_dividends_for_year_tool,
    filter_dividend_by_source_tool,
    calculate_ratio_tool,
    calculate_average_tool,
    get_total_dividends_for_year_tool,
]
