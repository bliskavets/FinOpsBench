from __future__ import annotations

"""tool_proxy.py

Expose the *decorated* versions of every helper found in ``tools_augmented.py``
so that HuggingFace *smolagents* can call them.  Each wrapper’s docstring
contains an explicit ``Args`` / ``Returns`` section because *smolagents* parses
these sections to build the JSON schema that drives tool-calling.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_schedules,
    get_default_schedule_name,
    get_schedule_id,
    get_repayment_amount,
    compare_numbers,
    convert_comparison_to_yes_no,
    get_credit_rating,
)

###############################################################################
# 🛠️  Thin wrappers around the underlying business-logic helpers
###############################################################################


@_make_tool
def list_schedules_tool() -> List[str]:
    """Return the names of every debt-repayment schedule stored in the DB.

    Args:
    Returns:
        A list with schedule names ordered alphabetically.
    """

    return list_schedules()


@_make_tool
def get_default_schedule_name_tool() -> str:
    """Return the *name* of the repayment schedule that is flagged as default.

    Args:
    Returns:
        Schedule name marked with ``is_default = 1`` in the database.
    """

    return get_default_schedule_name()


@_make_tool
def get_schedule_id_tool(schedule_name: str) -> int:
    """Translate a human-readable schedule name into its numeric identifier.

    Args:
        schedule_name: For example "ConsolidatedDebtSchedule".
    Returns:
        Integer primary-key ``id`` that corresponds to ``schedule_name``.
    """

    return get_schedule_id(schedule_name)


@_make_tool
def get_repayment_amount_tool(schedule_id: int, year: str) -> int:
    """Return the principal-repayment amount for a given schedule & year.

    Args:
        schedule_id: Numeric id obtained via ``get_schedule_id_tool``.
        year: Fiscal year label such as "2008" or "thereafter".
    Returns:
        Repayment amount expressed in whole US dollars.
    """

    return get_repayment_amount(schedule_id, year)


@_make_tool
def compare_numbers_tool(num1: int, num2: int) -> str:
    """Compare two integers and return a symbolic label.

    Args:
        num1: First integer value.
        num2: Second integer value.
    Returns:
        "first_greater"   – if ``num1`` > ``num2``
        "second_greater"  – if ``num2`` > ``num1``
        "equal"           – if both values are the same.
    """

    return compare_numbers(num1, num2)


@_make_tool
def convert_comparison_to_yes_no_tool(comparison: str) -> str:
    """Convert a comparison label into a "yes" / "no" answer.

    Args:
        comparison: Output returned by ``compare_numbers_tool``.
    Returns:
        "yes" if the first number is greater; otherwise "no".
    """

    return convert_comparison_to_yes_no(comparison)


@_make_tool
def get_credit_rating_tool(agency: str) -> Tuple[str, str]:
    """Return the credit rating & outlook for a specified rating agency.

    Args:
        agency: Agency name, e.g. "Moody's".
    Returns:
        A tuple ``(rating, outlook)`` such as ("A3", "Stable").
    """

    return get_credit_rating(agency)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_schedules_tool,
    get_default_schedule_name_tool,
    get_schedule_id_tool,
    get_repayment_amount_tool,
    compare_numbers_tool,
    convert_comparison_to_yes_no_tool,
    get_credit_rating_tool,  # noise / supplementary
]
