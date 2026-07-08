"""tool_proxy.py – Surface the augmented-finance helper functions as
Smolagent-compatible *tools* so that `agent_runner.py` can simply import the
`TOOLS` list and hand it to a `ToolCallingAgent`.

A *strict* docstring format is required by the `smolagents` JSON-schema
converter:
  • A high-level sentence describing what the tool does.
  • An **Args:** section that lists *every* parameter (if any) and describes it.
  • A **Returns:** section indicating the return type/value semantics.

Failure to include any of those pieces will raise a
`DocstringParsingException`, which is what happened in the original submission
for `get_total_contractual_obligations_tool`.  The docstrings below therefore
conform to the expected template for *all* tools.
"""
from __future__ import annotations

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # Decorator to create Tool objs

from tools_augmented import (
    list_obligation_categories,
    list_period_labels,
    get_amount_for_period,
    get_total_contractual_obligations,
    calculate_percentage,
    get_average_amount_across_periods,  # Decoy / distraction helper
)

###############################################################################
# Wrapped helpers (exposed to the LLM)                                       #
###############################################################################


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every contractual-obligation category in the database.

    Args:
    Returns:
        A list of contractual-obligation category names sorted alphabetically.
    """

    return list_obligation_categories()


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels recognised by the data model (e.g. "2008").

    Args:
    Returns:
        A list of period-label strings ordered by their insertion order.
    """

    return list_period_labels()


@_make_tool
def get_amount_for_period_tool(category: str, period_label: str) -> Optional[float]:
    """Look up the amount (in millions) for *category* within *period_label*.

    Args:
        category: The contractual-obligation category whose amount is needed.
        period_label: The time-period label (e.g. "2009-2010", "total").

    Returns:
        The numeric amount (in millions) if present; otherwise ``None``.
    """

    return get_amount_for_period(category, period_label)


@_make_tool
def get_total_contractual_obligations_tool(period_label: str = "total") -> float:
    """Return the grand-total contractual obligations for a given period.

    Args:
        period_label: The time-period label whose total is requested. The
            default value "total" yields the aggregated obligations across all
            periods.

    Returns:
        The total contractual obligations amount (in millions) for the period.
    """

    return get_total_contractual_obligations(period_label)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, *, round_to_int: bool = True) -> str:
    """Convert ``numerator / denominator`` into a percentage string.

    Args:
        numerator: The part (numerator) of the ratio.
        denominator: The whole (denominator) of the ratio. Must be non-zero.
        round_to_int: If ``True`` (default) the result is rounded to the nearest
            integer before formatting; otherwise the raw float is kept.

    Returns:
        A percentage expressed as a string such as "23%".
    """

    return calculate_percentage(numerator, denominator, round_to_int=round_to_int)


@_make_tool
def get_average_amount_across_periods_tool(category: str) -> Optional[float]:
    """Return the *average* amount for *category* across all periods (decoy).

    Args:
        category: The contractual-obligation category of interest.

    Returns:
        The average amount (in millions) across periods, or ``None`` if the
        database only contains NULLs for the category.
    """

    return get_average_amount_across_periods(category)


###############################################################################
# Public list consumed by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    list_obligation_categories_tool,
    list_period_labels_tool,
    get_amount_for_period_tool,
    get_total_contractual_obligations_tool,
    calculate_percentage_tool,
    get_average_amount_across_periods_tool,  # red-herring
]
