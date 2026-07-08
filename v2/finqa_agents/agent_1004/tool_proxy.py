from __future__ import annotations

"""tool_proxy.py – exposes the *augmented* finance helper functions to
smolagents so that an external driver such as ``agent_runner.py`` can build an
LLM agent that calls them.

Each public helper in ``tools_augmented.py`` is wrapped with the
``@_make_tool`` decorator which turns the function into a *smolagents* Tool
object (i.e. it picks up a JSON schema plus runtime metadata).  All wrapped
objects are collected in the module-level list ``TOOLS`` that the runner
imports.
"""

from typing import List, Dict, Any, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper imports – these perform the actual work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_months,
    get_period_id,
    get_repurchase_summary,
    get_daily_close_prices,
    get_average_prices_for_months,
    compute_range,
    executive_compensation_for,
)

###############################################################################
# One-to-one thin wrappers                                                    #
###############################################################################


@_make_tool
def list_reporting_months_tool(year: int) -> List[str]:
    """Return every month name present in the database for *year*.

    Args:
        year: Calendar year to query (e.g., ``2012``).

    Returns:
        A list of lower-case month names ("january", "february", …) ordered
        chronologically.
    """

    return list_reporting_months(year)


@_make_tool
def get_period_id_tool(month_name: str, year: int = 2012) -> int:
    """Convert a textual month such as ``"october"`` into its unique identifier.

    Args:
        month_name: Month to look up (case-insensitive).
        year: Calendar year of the month (defaults to ``2012``).

    Returns:
        The primary-key *id* of that month inside the database.
    """

    return get_period_id(month_name, year)


@_make_tool
def get_repurchase_summary_tool(period_id: int) -> Dict[str, Any]:
    """Fetch the *repurchase_summary* record for the supplied period.

    Args:
        period_id: Identifier obtained via ``get_period_id``.

    Returns:
        A dictionary with keys ``total_shares_purchased``, ``avg_price_paid``,
        ``shares_public_program`` and ``max_shares_remaining``.
    """

    return get_repurchase_summary(period_id)


@_make_tool
def get_daily_close_prices_tool(period_id: int) -> List[float]:
    """Return the daily *close* prices stored for the specified period.

    Args:
        period_id: Unique identifier of the reporting period whose closing
            prices should be returned.

    Returns:
        A list of closing-price floats ordered by trade date.
    """

    return get_daily_close_prices(period_id)


@_make_tool
def get_average_prices_for_months_tool(month_names: List[str], year: int = 2012) -> List[float]:
    """Directly retrieve the ``avg_price_paid`` value for each supplied month.

    Args:
        month_names: Sequence of month names (e.g., ["october", "november" …]).
        year: Calendar year the months belong to (defaults to ``2012``).

    Returns:
        A list of floats where each element corresponds 1-to-1 with
        *month_names*.
    """

    return get_average_prices_for_months(month_names, year)


@_make_tool
def compute_range_tool(values: List[float]) -> float:
    """Compute the mathematical range ``max(values) – min(values)``.

    Args:
        values: A non-empty list of numeric values.

    Returns:
        The range rounded to two decimal places.
    """

    return compute_range(values)


@_make_tool
def executive_compensation_for_tool(name_substr: str) -> List[Tuple[str, int, float, float]]:
    """Retrieve executive-compensation rows matching *name_substr*.

    Args:
        name_substr: Sub-string to match within executive names (case-insensitive).

    Returns:
        A list of tuples ``(exec_name, year, cash_bonus, stock_award)``.
        Note: This tool is a deliberate distraction for the target task.
    """

    return executive_compensation_for(name_substr)


# ---------------------------------------------------------------------------
# Registry exported for agent_runner.py                                       
# ---------------------------------------------------------------------------

TOOLS = [
    list_reporting_months_tool,
    get_period_id_tool,
    get_repurchase_summary_tool,
    get_daily_close_prices_tool,
    get_average_prices_for_months_tool,
    compute_range_tool,
    executive_compensation_for_tool,
]
