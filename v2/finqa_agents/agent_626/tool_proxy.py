from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the **exact** set of tool wrappers that the evaluation
script (agent_runner.py) expects.  Each wrapper is decorated with
`@_make_tool` from the *smolagents* library so that it becomes a
`smolagents.Tool` instance.  The wrappers delegate all logic to the
corresponding helper functions defined in *tools_augmented.py*.

The resulting list of Tool objects is published as the public variable
`TOOLS` which agent_runner.py imports.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_lease_types,
    list_periods_with_commitments,
    list_periods_between,
    get_commitment_amount,
    get_operating_commitment,
    get_capital_commitment,
    get_sponsorship_commitment,
    sum_commitments,
    average_commitment,
    median_commitment,
    highest_commitment_period,
    format_usd,
)

###############################################################################
# 1️⃣  Thin wrappers turning plain functions into smolagents.Tool instances   #
###############################################################################


@_make_tool
def list_all_lease_types_tool() -> List[str]:
    """Return every lease-category name stored in the database.

    Returns:
        A list of lease category names (e.g., ["capital", "operating", ...]).
    """

    return list_all_lease_types()


@_make_tool
def list_periods_with_commitments_tool(lease_type: str) -> List[str]:
    """List all period labels for which *lease_type* has a commitment.

    Args:
        lease_type: Lease category (e.g., "operating").

    Returns:
        Chronologically ordered list of period labels (e.g., ["2010", "2011", …]).
    """

    return list_periods_with_commitments(lease_type)


@_make_tool
def list_periods_between_tool(start_label: str, end_label: str) -> List[str]:
    """Return every period label between *start_label* and *end_label* (inclusive).

    Args:
        start_label: First period label (e.g., "2010").
        end_label:   Last period label (e.g., "2014").

    Returns:
        Chronologically ordered list of period labels covering the range.
    """

    return list_periods_between(start_label, end_label)


@_make_tool
def get_commitment_amount_tool(lease_type: str, period_label: str) -> int:
    """Retrieve the dollar amount for the specified lease-type / period.

    Args:
        lease_type:   Lease category (e.g., "operating").
        period_label: Period label (e.g., "2012").

    Returns:
        Commitment amount in whole US dollars.
    """

    return get_commitment_amount(lease_type, period_label)


@_make_tool
def get_operating_commitment_tool(period_label: str) -> int:
    """Shortcut wrapper for *operating* lease commitments.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """

    return get_operating_commitment(period_label)


@_make_tool
def get_capital_commitment_tool(period_label: str) -> int:
    """Shortcut wrapper for *capital* lease commitments.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """

    return get_capital_commitment(period_label)


@_make_tool
def get_sponsorship_commitment_tool(period_label: str) -> int:
    """Shortcut wrapper for *sponsorship/licensing & other* commitments.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """

    return get_sponsorship_commitment(period_label)


@_make_tool
def sum_commitments_tool(lease_type: str, period_labels: List[str]) -> int:
    """Sum commitments for *lease_type* across the provided periods.

    Args:
        lease_type:    Lease category (e.g., "operating").
        period_labels: List of period labels.

    Returns:
        Total commitment amount in whole US dollars.
    """

    return sum_commitments(lease_type, period_labels)


@_make_tool
def average_commitment_tool(lease_type: str, period_labels: List[str]) -> float:
    """Compute the arithmetic mean for *lease_type* over *period_labels*.

    Args:
        lease_type:    Lease category (e.g., "operating").
        period_labels: List of period labels.

    Returns:
        The average commitment expressed as a floating-point number.
    """

    return average_commitment(lease_type, period_labels)


@_make_tool
def median_commitment_tool(lease_type: str, period_labels: List[str]) -> float:
    """Return the median commitment value – useful mostly as a distractor.

    Args:
        lease_type:    Lease category (e.g., "operating").
        period_labels: List of period labels.

    Returns:
        Median commitment as a float.
    """

    return median_commitment(lease_type, period_labels)


@_make_tool
def highest_commitment_period_tool(lease_type: str) -> Tuple[str, int]:
    """Identify the period with the highest commitment for *lease_type*.

    Args:
        lease_type: Lease category (e.g., "operating").

    Returns:
        A tuple of (period_label, amount).
    """

    return highest_commitment_period(lease_type)


@_make_tool
def format_usd_tool(value: float) -> str:
    """Format *value* with exactly one decimal place (e.g., "16759.5").

    Args:
        value: Numeric value to format.

    Returns:
        A string formatted with one decimal place.
    """

    return format_usd(value)

###############################################################################
# 2️⃣  The list imported by agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_all_lease_types_tool,
    list_periods_with_commitments_tool,
    list_periods_between_tool,
    get_commitment_amount_tool,
    get_operating_commitment_tool,
    get_capital_commitment_tool,
    get_sponsorship_commitment_tool,
    sum_commitments_tool,
    average_commitment_tool,
    median_commitment_tool,
    highest_commitment_period_tool,
    format_usd_tool,
]