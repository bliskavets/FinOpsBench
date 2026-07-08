from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as
`smolagents`-compatible tools so that they can be consumed by
`agent_runner.py`.

Each tool **must** have a full Google-style *Args* section because
`smolagents` auto-generates a JSON schema from the docstring.  Omitting a
parameter description will raise a `DocstringParsingException`, which is
what happened in the previous version of this file.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    convert_shares,
    get_expense_amount,
    get_random_financial_quote,
    get_share_positions,
    usd_per_share,
)

###############################################################################
# Core tools – required for the calculation
###############################################################################


@_make_tool
def get_expense_amount_tool(
    award_name: str,
    report_date: str,
    expense_type: str = "unrecognised",
) -> float:
    """Return the requested compensation-expense amount in plain USD.

    Args:
        award_name: Name of the equity-award programme (e.g. ``"performance_retention"``).
        report_date: Measurement date in ISO format (``YYYY-MM-DD``).
        expense_type: Expense category to fetch (usually ``"recognised"`` or
            ``"unrecognised"``).  Defaults to ``"unrecognised"``.

    Returns:
        The expense amount expressed in *plain* USD (not millions).
    """

    return get_expense_amount(award_name, report_date, expense_type=expense_type)


@_make_tool
def get_share_positions_tool(award_name: str, report_date: str) -> List[Dict]:
    """Fetch **all** share-position rows for the specified award and date.

    Args:
        award_name: Equity-award programme name.
        report_date: ISO-formatted date string (``YYYY-MM-DD``).

    Returns:
        A list of dictionaries where each dict contains:

        * ``shares`` – *float*: the numeric share count in the original unit.
        * ``unit``   – *str*  : one of ``"units"``, ``"thousand"`` or ``"million"``.
    """

    return get_share_positions(award_name, report_date)


@_make_tool
def convert_shares_tool(value: float, from_unit: str, to_unit: str = "units") -> float:
    """Convert a share count between magnitude units.

    Args:
        value: Numeric share amount to convert.
        from_unit: Unit of *value* – must be ``"units"``, ``"thousand"`` or ``"million"``.
        to_unit: Desired output unit.  Defaults to ``"units"``.

    Returns:
        The share count expressed in the *to_unit* magnitude.
    """

    return convert_shares(value, from_unit, to_unit)


@_make_tool
def usd_per_share_tool(total_usd: float, number_of_shares_units: float) -> float:
    """Compute *USD per share*.

    Args:
        total_usd: Dollar amount in the numerator.
        number_of_shares_units: Share count in individual units (denominator).

    Returns:
        The resulting dollars-per-share figure.
    """

    return usd_per_share(total_usd, number_of_shares_units)

###############################################################################
# Distraction / flavour tool – not needed for the optimal solution
###############################################################################


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random (and irrelevant) investing quote.

    Args:
    Returns:
        A one-liner investing quote selected at random.
    """

    return get_random_financial_quote()

###############################################################################
# The list imported by agent_runner.py
###############################################################################

TOOLS = [
    get_expense_amount_tool,
    get_share_positions_tool,
    convert_shares_tool,
    usd_per_share_tool,
    get_random_financial_quote_tool,
]
