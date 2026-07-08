from __future__ import annotations

"""smolagents-compatible *tool proxy* for the synthetic-finance environment.

This module exposes a list called ``TOOLS`` holding every callable that the
LLM agent is allowed to invoke.  Each callable is produced by decorating the
underlying helper from *tools_augmented.py* with ``@smolagents.tools.tool`` so
that the `smolagents` runner can auto-generate JSON schemas for the function’s
signature.

!!! VERY IMPORTANT !!!
`smolagents` is strict about docstrings: every parameter appearing in the
function signature **must** be documented under an ``Args:`` section, and the
``Returns:`` section must also be present.  Failing to do so leads to the
``DocstringParsingException`` we just saw.  Hence, every wrapper below has a
proper Google-style docstring.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain business-logic imports – the real work is done here
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_yearly_repurchase_total,
    get_monthly_repurchase_shares,
    get_quarter_months,
    get_quarterly_repurchase_total,
    get_quarterly_eps,
    list_repurchase_programs,
    get_employee_stock_grants_for_month,
)

# ---------------------------------------------------------------------------
# Primary, task-relevant tools
# ---------------------------------------------------------------------------


@_make_tool
def get_yearly_repurchase_total_tool(year: int) -> int:  # noqa: D401 – imperative style
    """Return **total** shares repurchased in a given calendar year.

    Args:
        year: Four-digit calendar year (e.g. ``2014``).

    Returns:
        Total number of shares repurchased during *year*.
    """

    return get_yearly_repurchase_total(year)


@_make_tool
def get_monthly_repurchase_shares_tool(year: int, month: int) -> int:
    """Return shares repurchased in a specific calendar month.

    Args:
        year: Four-digit calendar year (e.g. ``2014``).
        month: Calendar month number where ``1 = Jan … 12 = Dec``.

    Returns:
        Number of shares repurchased during the requested month.
    """

    return get_monthly_repurchase_shares(year, month)


@_make_tool
def get_quarter_months_tool(quarter: int) -> List[int]:
    """Return the three month numbers that constitute a fiscal quarter.

    Args:
        quarter: Fiscal quarter (``1``, ``2``, ``3`` or ``4``).

    Returns:
        A list with the three month numbers belonging to *quarter*.
        Example: ``4 → [10, 11, 12]``.
    """

    return get_quarter_months(quarter)


@_make_tool
def get_quarterly_repurchase_total_tool(year: int, quarter: int) -> int:
    """Return total shares repurchased within a given fiscal quarter.

    Args:
        year: Four-digit calendar year (e.g. ``2014``).
        quarter: Fiscal quarter (``1``-``4``).

    Returns:
        Shares repurchased over the entire quarter.
    """

    return get_quarterly_repurchase_total(year, quarter)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – included for parity with the environment
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_eps_tool(year: int, quarter: int) -> float:
    """Return earnings-per-share for a fiscal quarter (noise helper).

    Args:
        year: Fiscal year.
        quarter: Fiscal quarter (``1``-``4``).

    Returns:
        Reported EPS figure for the specified period.
    """

    return get_quarterly_eps(year, quarter)


@_make_tool
def list_repurchase_programs_tool() -> List[Dict[str, Any]]:
    """List meta-data for all board-authorised share-repurchase programmes.

    Args:
        None

    Returns:
        A list of dictionaries – one per repurchase programme – containing
        keys: ``id``, ``program_name``, ``authorised_shares``, ``start_date``,
        and ``end_date``.
    """

    return list_repurchase_programs()


@_make_tool
def get_employee_stock_grants_for_month_tool(year: int, month: int) -> int:
    """Return total shares granted to employees in a calendar month.

    Args:
        year: Four-digit calendar year.
        month: Month number (``1``-``12``).

    Returns:
        Total number of shares granted to employees in the month.
    """

    return get_employee_stock_grants_for_month(year, month)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools required for the optimal reasoning path
    get_yearly_repurchase_total_tool,
    get_monthly_repurchase_shares_tool,
    get_quarter_months_tool,
    get_quarterly_repurchase_total_tool,
    # Extra / distraction tools
    get_quarterly_eps_tool,
    list_repurchase_programs_tool,
    get_employee_stock_grants_for_month_tool,
]
