from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public *tool proxy* that exposes the domain-specific helper functions found in
`tools_augmented.py` as *smolagents* compatible tools.  The list `TOOLS` is
imported by `agent_runner.py` to build the `ToolCallingAgent`.

Each wrapper is a very thin layer that:
1. Re-exports the original helper while preserving its return value.
2. Adds a thorough Google-style docstring so that *smolagents* can derive the
   JSON schema required for OpenAI function-calling.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_instrument_id_by_name as _find_instrument_id_by_name,
    get_yearly_maturity as _get_yearly_maturity,
    calculate_difference as _calculate_difference,
    percentage_from_fraction as _percentage_from_fraction,
    get_latest_interest_rate as _get_latest_interest_rate,
    list_hedging_counterparties as _list_hedging_counterparties,
)

###############################################################################
#                              TOOL WRAPPERS                                 #
###############################################################################

@_make_tool
def find_instrument_id_by_name(keyword: str) -> List[Tuple[int, str, str]]:  # noqa: D401
    """Search *instruments* for names containing the given keyword.

    Args:
        keyword (str): Case-insensitive substring that must appear in the
            instrument's *name* (e.g. "consolidated debt").

    Returns:
        List[Tuple[int, str, str]]: A list of tuples ``(instrument_id, name,
        category)``.  The list is empty when nothing matches.
    """
    return _find_instrument_id_by_name(keyword)


@_make_tool
def get_yearly_maturity(instrument_id: int, year: str) -> int:  # noqa: D401
    """Return the scheduled maturity amount for a given instrument & year.

    Args:
        instrument_id (int): Primary-key ID obtained from
            ``find_instrument_id_by_name``.
        year (str): Year label exactly as stored in DB, e.g. "2009" or "2010".

    Returns:
        int: Maturity amount in *thousands of USD*.
    """
    return _get_yearly_maturity(instrument_id, year)


@_make_tool
def calculate_difference(previous_value: int, current_value: int) -> int:  # noqa: D401
    """Compute ``current_value − previous_value``.

    Args:
        previous_value (int): Older/earlier figure.
        current_value (int): Newer/later figure.

    Returns:
        int: Signed arithmetic difference.
    """
    return _calculate_difference(previous_value, current_value)


@_make_tool
def percentage_from_fraction(numerator: int, denominator: int, decimals: int = 1) -> str:  # noqa: D401,E501
    """Convert a fraction into a truncated percentage string.

    Args:
        numerator (int): Numerator of the fraction.
        denominator (int): Denominator of the fraction (must be non-zero).
        decimals (int, optional): Number of decimal places to *truncate* to.
            Defaults to ``1``.

    Returns:
        str: Percentage formatted like "-40.1%".
    """
    return _percentage_from_fraction(numerator, denominator, decimals)


# -------------------------- Distractor tools ------------------------------- #

@_make_tool
def get_latest_interest_rate(instrument_id: int, rate_type: str = "fixed") -> float:  # noqa: D401,E501
    """Fetch the most recent interest rate for an instrument.

    Args:
        instrument_id (int): ID of the instrument.
        rate_type (str, optional): Either "fixed" or "floating". Defaults to
            "fixed".

    Returns:
        float: Interest rate as a percentage (e.g. ``5.75``).
    """
    return _get_latest_interest_rate(instrument_id, rate_type)


@_make_tool
def list_hedging_counterparties(instrument_id: int) -> List[str]:  # noqa: D401
    """List counterparties for hedging contracts tied to an instrument.

    Args:
        instrument_id (int): ID of the instrument.

    Returns:
        List[str]: Unique counterparty names.
    """
    return _list_hedging_counterparties(instrument_id)


###############################################################################
#                             TOOL REGISTRY                                  #
###############################################################################

TOOLS = [
    find_instrument_id_by_name,
    get_yearly_maturity,
    calculate_difference,
    percentage_from_fraction,
    get_latest_interest_rate,      # distractor
    list_hedging_counterparties,   # distractor
]