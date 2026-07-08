from __future__ import annotations

"""Proxy layer that exposes the *augmented* finance-database helpers as
smolagents-compatible tools.  Each wrapper simply decorates the real Python
function defined in ``tools_augmented.py`` with ``@_make_tool`` and supplies a
Napoleon-style docstring so that *smolagents* can auto-generate a JSON schema
for the function signature.

The wrapped callables are collected in the ``TOOLS`` list that
``agent_runner.py`` expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers implemented in the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_types,
    get_all_period_labels,
    get_earliest_future_period_label,
    get_obligation_amount_for_period,
    get_total_obligation_amount,
    sample_random_period_label,
    get_average_obligation_amount,
)

###############################################################################
# 🛠️  TOOL WRAPPERS (decorated for smolagents)
###############################################################################

@_make_tool
def list_obligation_types_tool() -> List[str]:
    """Return **all** obligation types stored in the synthetic finance database.

    Example:
        ["minimum", "performance_incentive", "product_supply"]

    Returns:
        List of obligation-type strings sorted alphabetically.
    """

    return list_obligation_types()


@_make_tool
def get_all_period_labels_tool() -> List[str]:
    """Return fiscal-period labels in chronological order (earliest first).

    Returns:
        List of period labels such as ["2017", "2018", …].
    """

    return get_all_period_labels()


@_make_tool
def get_earliest_future_period_label_tool() -> str:
    """Return the label of the earliest (upcoming) fiscal period.

    Useful for identifying the next 12-month bucket to be evaluated.

    Returns:
        Period label string (e.g., "2017").
    """

    return get_earliest_future_period_label()


@_make_tool
def get_obligation_amount_for_period_tool(period_label: str, obligation_type: str = "minimum") -> int:
    """Return the obligation amount (in *thousands* of USD) for a given period
    and obligation type.

    Args:
        period_label: Fiscal period label (e.g., "2017").
        obligation_type: Obligation type to query (default: "minimum").

    Returns:
        Amount, expressed in thousands of USD, for the requested period/type.
    """

    return get_obligation_amount_for_period(period_label, obligation_type)


@_make_tool
def get_total_obligation_amount_tool(obligation_type: str = "minimum") -> int:
    """Return the *total* obligation amount across **all** periods for the given
    obligation type.

    Args:
        obligation_type: The obligation type to aggregate (default ``"minimum"``).

    Returns:
        Total amount (in thousands of USD) for the specified obligation type.
    """

    return get_total_obligation_amount(obligation_type)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not essential for the core question)
# ---------------------------------------------------------------------------

@_make_tool
def sample_random_period_label_tool() -> str:
    """Pick and return a random fiscal-period label (purely for exploration).

    Returns:
        Random period label string.
    """

    return sample_random_period_label()


@_make_tool
def get_average_obligation_amount_tool(obligation_type: str) -> float:
    """Return the *average* obligation amount for a given type across periods.

    Args:
        obligation_type: Obligation type whose average amount is requested.

    Returns:
        Average amount (in thousands of USD) for the given obligation type.
    """

    return get_average_obligation_amount(obligation_type)


###############################################################################
# Exported list of tool callables
###############################################################################

TOOLS = [
    list_obligation_types_tool,
    get_all_period_labels_tool,
    get_earliest_future_period_label_tool,
    get_obligation_amount_for_period_tool,
    get_total_obligation_amount_tool,
    # Distractors
    sample_random_period_label_tool,
    get_average_obligation_amount_tool,
]
