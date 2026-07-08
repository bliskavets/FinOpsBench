from __future__ import annotations

"""tool_proxy.py

This module exposes *smolagents* ``Tool`` wrappers around every helper
function defined in ``tools_augmented.py``.  The wrappers are minimal – they
just forward the call while providing docstrings that allow *smolagents* to
infer JSON schemas automatically.  A constant ``TOOLS`` lists the wrapped
objects and is imported by ``agent_runner.py``.
"""

from typing import List, Tuple, Optional, Dict, Any  # noqa: F401  (needed for type hints in docstrings)

from tools_augmented import (
    list_period_ids_for_fiscal_year,
    get_period_start_date,
    list_public_program_ids,
    is_program_public,
    get_program_name,
    list_purchase_ids_for_period,
    get_purchase_details,
    get_purchase_price_per_share,
    sum_public_shares_in_period,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Calendar-period related wrappers
###############################################################################


@_make_tool
def list_period_ids_for_fiscal_year_tool(year: int) -> List[int]:
    """Return the calendar-period IDs belonging to a fiscal year.

    Args:
        year: Fiscal year (e.g., ``2006``).

    Returns:
        A list of integer IDs ordered by their start date.
    """

    return list_period_ids_for_fiscal_year(year)


@_make_tool
def get_period_start_date_tool(period_id: int) -> str:
    """Return the ISO start-date (``YYYY-MM-DD``) of a calendar period.

    Args:
        period_id: Identifier of the period.

    Returns:
        The start date of the period in ``YYYY-MM-DD`` format.
    """

    return get_period_start_date(period_id)

###############################################################################
# Programme-related wrappers
###############################################################################


@_make_tool
def list_public_program_ids_tool() -> List[int]:
    """Return IDs of every *publicly announced* repurchase programme.

    Returns:
        A list containing programme IDs.
    """

    return list_public_program_ids()


@_make_tool
def is_program_public_tool(program_id: int) -> bool:
    """Tell whether a repurchase programme was publicly announced.

    Args:
        program_id: Programme identifier.

    Returns:
        ``True`` if the programme was publicly announced, else ``False``.
    """

    return is_program_public(program_id)


@_make_tool
def get_program_name_tool(program_id: int) -> str:
    """Return the human-readable name of a repurchase programme.

    Args:
        program_id: Programme identifier.

    Returns:
        Programme name as a string.
    """

    return get_program_name(program_id)

###############################################################################
# Purchase-fact wrappers
###############################################################################


@_make_tool
def list_purchase_ids_for_period_tool(period_id: int) -> List[int]:
    """Return IDs of *all* purchase rows executed in a period.

    Args:
        period_id: Calendar-period identifier.

    Returns:
        A list of purchase record IDs.
    """

    return list_purchase_ids_for_period(period_id)


@_make_tool
def get_purchase_details_tool(purchase_id: int) -> Tuple[int, int, int]:
    """Return ``(period_id, program_id, shares)`` for a purchase record.

    Args:
        purchase_id: Identifier of the purchase record.

    Returns:
        Tuple ``(period_id, program_id, shares)``.
    """

    return get_purchase_details(purchase_id)


@_make_tool
def get_purchase_price_per_share_tool(purchase_id: int) -> Optional[float]:
    """Return the execution price per share (may be ``None``).

    Args:
        purchase_id: Purchase record identifier.

    Returns:
        Price per share as float or ``None`` if unavailable.
    """

    return get_purchase_price_per_share(purchase_id)

###############################################################################
# Aggregation helper
###############################################################################


@_make_tool
def sum_public_shares_in_period_tool(period_id: int) -> int:
    """Return the number of shares bought under public programmes in a period.

    Args:
        period_id: Calendar-period identifier.

    Returns:
        Integer count of shares.
    """

    return sum_public_shares_in_period(period_id)

###############################################################################
# List of all exposed tools – imported by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_period_ids_for_fiscal_year_tool,
    get_period_start_date_tool,
    list_public_program_ids_tool,
    is_program_public_tool,
    get_program_name_tool,
    list_purchase_ids_for_period_tool,
    get_purchase_details_tool,
    get_purchase_price_per_share_tool,
    sum_public_shares_in_period_tool,
]