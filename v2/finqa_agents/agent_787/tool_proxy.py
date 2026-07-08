from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A thin *adapter* layer between the raw helper functions defined in
`tools_augmented.py` and HuggingFace's **smolagents** tool-calling interface.

Each function below is merely a light wrapper around the corresponding helper
in `tools_augmented.py`; the only purpose of the wrapper is to expose a JSON
schema that smolagents can inspect and to provide concise, self-contained
DocStrings (with an "Args:" section) so that the library does not raise schema
validation errors.

The public contract expected by `agent_runner.py` is a single module-level
variable named **TOOLS** – a list containing *all* decorated tool callables.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (business logic hiding the direct SQL / data access)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_id,
    list_periods_in_quarter,
    get_period_id,
    get_shares_purchased,
    get_total_shares_in_quarter,
    calculate_percentage,
    get_stock_price_on,
    get_average_price_for_period,
)

###############################################################################
# Core tools – required to solve the task
###############################################################################


@_make_tool
def get_quarter_id_tool(year: int, quarter: int) -> int:  # noqa: D401
    """Return the internal surrogate key for a given calendar quarter.

    Args:
        year: Four-digit calendar year (e.g. ``2016``).
        quarter: Quarter number (1–4).

    Returns:
        Primary-key integer identifying the requested quarter.
    """

    return get_quarter_id(year, quarter)


@_make_tool
def list_periods_in_quarter_tool(quarter_id: int) -> List[str]:  # noqa: D401
    """List the human-readable period labels that belong to *quarter_id*.

    Args:
        quarter_id: Surrogate key for the quarter (output of
            ``get_quarter_id_tool``).

    Returns:
        Ordered list of period labels (e.g. ``["Oct. 1 through Oct. 31", …]``).
    """

    return list_periods_in_quarter(quarter_id)


@_make_tool
def get_period_id_tool(quarter_id: int, month_abbr: str) -> int:  # noqa: D401
    """Return the *period.id* for *month_abbr* within *quarter_id*.

    Args:
        quarter_id: Surrogate key for the quarter.
        month_abbr: Three-letter month abbreviation (e.g. ``"Dec"``).

    Returns:
        Integer ID of the matching period row.
    """

    return get_period_id(quarter_id, month_abbr)


@_make_tool
def get_shares_purchased_tool(period_id: int) -> int:  # noqa: D401
    """Return the exact number of shares purchased in *period_id*.

    Args:
        period_id: Surrogate key for a specific period row.

    Returns:
        Integer count of shares repurchased during that period.
    """

    return get_shares_purchased(period_id)


@_make_tool
def get_total_shares_in_quarter_tool(quarter_id: int) -> int:  # noqa: D401
    """Return the total shares repurchased across an entire quarter.

    Args:
        quarter_id: Surrogate key that identifies the quarter.

    Returns:
        Integer total of shares purchased in that quarter.
    """

    return get_total_shares_in_quarter(quarter_id)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, rounded: bool = True) -> str:  # noqa: D401
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        rounded: If ``True`` (default) round to nearest whole number; otherwise
            keep two-decimal precision.

    Returns:
        Percentage string such as ``"34%"`` or ``"33.98%"``.
    """

    return calculate_percentage(part, whole, rounded)

###############################################################################
# Supplementary / distraction tools – *not* essential for the optimal answer
###############################################################################


@_make_tool
def get_stock_price_on_tool(iso_date: str) -> float:  # noqa: D401
    """Return the closing stock price for *iso_date* (YYYY-MM-DD).

    Args:
        iso_date: ISO-formatted date string.

    Returns:
        Floating-point closing price.
    """

    return get_stock_price_on(iso_date)


@_make_tool
def get_average_price_for_period_tool(period_id: int) -> Optional[float]:  # noqa: D401
    """Return the average price paid per share in *period_id*.

    Args:
        period_id: Surrogate key that identifies a specific period row.

    Returns:
        Floating-point average price or ``None`` if not recorded.
    """

    return get_average_price_for_period(period_id)

# ---------------------------------------------------------------------------
# Public export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_quarter_id_tool,
    list_periods_in_quarter_tool,
    get_period_id_tool,
    get_shares_purchased_tool,
    get_total_shares_in_quarter_tool,
    calculate_percentage_tool,
    get_stock_price_on_tool,
    get_average_price_for_period_tool,
]
