from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper layer that exposes the helper functions defined in
``tools_augmented.py`` as *smolagents*-compatible tools.  Each wrapper is
annotated with ``@_make_tool`` so the agent can discover and invoke it via
function calls.

The only requirement placed on this file by ``agent_runner.py`` is that it
must define a **TOOLS** list containing the decorated callables.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_event_types,
    list_quarters_for_year,
    get_quarterly_cash_for_event,
    compute_sum,
    compute_ratio,
)

###############################################################################
# Decorated tool wrappers
###############################################################################


@_make_tool
def list_event_types_tool() -> List[str]:
    """Return *all* cash-flow event names present in the synthetic dataset.

    Args:
    Returns:
        List[str]: An alphabetically sorted list such as
        ``["DIVIDEND", "SHARE_REPURCHASE", "STOCK_OPT_EX", ...]``.
    """

    return list_event_types()


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the quarter numbers (1-4) for which data exists in ``year``.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        List[int]: Sorted list of quarter numbers available for the given
        year, for example ``[1, 2, 3, 4]``.
    """

    return list_quarters_for_year(year)


@_make_tool
def get_quarterly_cash_for_event_tool(
    year: int,
    quarter: int,
    event_name: str,
    currency: str = "USD",
) -> Optional[float]:
    """Fetch the cash amount for ``event_name`` in the specified period.

    Args:
        year: Fiscal year (e.g. ``2013``).
        quarter: Quarter number (1-4).
        event_name: Name of the cash-flow event, for example
            ``"STOCK_OPT_EX"``.
        currency: ISO currency code to filter on; defaults to ``"USD"``.

    Returns:
        Optional[float]: Cash amount (in **millions**) for the requested
        combination, or ``None`` if no record exists.
    """

    return get_quarterly_cash_for_event(year, quarter, event_name, currency=currency)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the supplied ``values``.

    Args:
        values: List of numeric values to add together.

    Returns:
        float: The total of the numbers.
    """

    return compute_sum(values)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Compute ``numerator / denominator`` rounded to ``decimals`` places.

    Args:
        numerator: Value that appears on the top of the fraction.
        denominator: Value that appears on the bottom of the fraction.
        decimals: Number of decimal places to round to (default **2**).

    Returns:
        str: Formatted ratio, for example ``"1.88"``.
    """

    return compute_ratio(numerator, denominator, decimals=decimals)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_event_types_tool,
    list_quarters_for_year_tool,
    get_quarterly_cash_for_event_tool,
    compute_sum_tool,
    compute_ratio_tool,
]
