from __future__ import annotations

"""Proxy layer that exposes the domain-specific functions to *smolagents*.

The *_make_tool* decorator converts ordinary Python callables into
`smpolagents.Tool` objects by auto-generating the JSON schema expected by
OpenAI-function calling models.  Each public function below is therefore a
*thin* wrapper around the real implementation in *tools_augmented.py* – it
adds nothing but a clear docstring so the decorator can successfully parse
all parameters.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_opening_balance,
    get_options_granted,
    get_options_exercised,
    get_options_forfeited,
    compute_net_activity,
    compute_year_end_balance,
    percentage_change,
    get_intrinsic_value_of_options,
)

###############################################################################
#                              Tool wrappers                                 #
###############################################################################


@_make_tool
def get_opening_balance_tool(year: int) -> int:
    """Return the outstanding-option balance on **1-January** of *year*.

    Args:
        year: Fiscal year whose opening balance is requested (e.g., 2005).

    Returns:
        Number of options outstanding at the beginning of *year*.
    """

    return get_opening_balance(year)


@_make_tool
def get_options_granted_tool(year: int) -> int:
    """Return the count of options **granted** during *year*.

    Args:
        year: Fiscal year of interest (e.g., 2008).

    Returns:
        Options granted in the specified year.
    """

    return get_options_granted(year)


@_make_tool
def get_options_exercised_tool(year: int) -> int:
    """Return the number of options **exercised** during *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Options exercised in the specified year.
    """

    return get_options_exercised(year)


@_make_tool
def get_options_forfeited_tool(year: int) -> int:
    """Return the number of options **forfeited** during *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Options forfeited in the specified year.
    """

    return get_options_forfeited(year)


@_make_tool
def compute_net_activity_tool(granted: int, exercised: int, forfeited: int) -> int:
    """Compute net change in outstanding options for a fiscal year.

    Formula: ``granted − exercised − forfeited``.

    Args:
        granted:   Options granted in the period.
        exercised: Options exercised in the period.
        forfeited: Options forfeited in the period.

    Returns:
        Net change (could be positive or negative).
    """

    return compute_net_activity(granted, exercised, forfeited)


@_make_tool
def compute_year_end_balance_tool(opening_balance: int, net_activity: int) -> int:
    """Derive the 31-December outstanding balance for a year.

    Args:
        opening_balance: Balance on 1-Jan of the year.
        net_activity:    Net change during the year (granted − exercised − forfeited).

    Returns:
        Outstanding-option balance at 31-Dec of the year.
    """

    return compute_year_end_balance(opening_balance, net_activity)


@_make_tool
def percentage_change_tool(initial_value: int, final_value: int, precision: int = 1) -> str:
    """Return percentage change from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric value.
        final_value:   Ending numeric value.
        precision:     Number of decimal places to round to (default: 1).

    Returns:
        Percentage change formatted with a trailing '%' sign, e.g. "-21.5%".
    """

    return percentage_change(initial_value, final_value, precision)


# A decoy / auxiliary tool to enlarge the action space
@_make_tool
def get_intrinsic_value_of_options_tool(year: int, status: str = "outstanding") -> str:
    """Return the disclosed intrinsic value of options (not required for answer).

    Args:
        year:   Fiscal year (e.g., 2008).
        status: Either "outstanding" or "exercisable". Defaults to "outstanding".

    Returns:
        Disclosure string such as "$66 million", or a fallback message.
    """

    return get_intrinsic_value_of_options(year, status)


###############################################################################
#                           Aggregate tool list                              #
###############################################################################

TOOLS: List = [
    get_opening_balance_tool,
    get_options_granted_tool,
    get_options_exercised_tool,
    get_options_forfeited_tool,
    compute_net_activity_tool,
    compute_year_end_balance_tool,
    percentage_change_tool,
    get_intrinsic_value_of_options_tool,  # decoy
]

__all__ = ["TOOLS"]