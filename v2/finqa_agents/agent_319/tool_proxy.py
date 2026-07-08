from __future__ import annotations

"""tool_proxy.py
Expose the augmented finance-database helpers as *smolagents* tools so that
`agent_runner.py` can import and use them.

Every underlying helper in *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator.  The wrapper functions merely forward the
call after providing a docstring that the decorator can turn into a JSON
schema for the LLM to consume.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_instruments_by_rate,
    get_instrument_ids_by_maturity_year,
    get_description,
    get_principal_amount,
    sum_principal_amounts,
    calculate_ratio,
    list_all_maturities,
    get_total_principal_by_rate,
)

###############################################################################
# Wrappers – the actual *tools* the agent can invoke
###############################################################################


@_make_tool
def list_instruments_by_rate_tool(rate_type: str) -> List[Tuple[int, str]]:
    """Return ``(instrument_id, description)`` pairs for instruments of a rate type.

    Args:
        rate_type: Rate classification such as "Floating", "Fixed", etc.

    Returns:
        A list of tuples where each tuple contains the primary-key instrument
        ID and its human-readable description.
    """
    return list_instruments_by_rate(rate_type)


@_make_tool
def get_instrument_ids_by_maturity_year_tool(
    year: int, rate_type: Optional[str] = None
) -> List[int]:
    """Retrieve instrument IDs maturing in a given calendar *year*.

    Args:
        year: Four-digit calendar year (e.g. 2015).
        rate_type: Optional rate-type filter (e.g. "Floating").  When omitted,
            instruments of all rate types are returned.

    Returns:
        A list of instrument IDs matching the criteria.
    """
    return get_instrument_ids_by_maturity_year(year, rate_type)


@_make_tool
def get_description_tool(instrument_id: int) -> str:
    """Return the human-readable description for *instrument_id*.

    Args:
        instrument_id: Primary-key identifier of the debt instrument.

    Returns:
        Description string stored in the database.
    """
    return get_description(instrument_id)


@_make_tool
def get_principal_amount_tool(instrument_id: int) -> float:
    """Return principal amount (in millions USD) for *instrument_id*.

    Args:
        instrument_id: Primary-key identifier of the debt instrument.

    Returns:
        Principal amount expressed in millions of U.S. dollars.
    """
    return get_principal_amount(instrument_id)


@_make_tool
def sum_principal_amounts_tool(instrument_ids: List[int]) -> float:
    """Aggregate principals for a list of instrument IDs.

    Args:
        instrument_ids: List of instrument IDs whose principal amounts will be
            summed.

    Returns:
        Cumulative principal amount (millions USD) across the provided IDs.
    """
    return sum_principal_amounts(instrument_ids)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute *numerator ÷ denominator* rounded to *decimals* places.

    Args:
        numerator: Dividend of the ratio.
        denominator: Divisor of the ratio.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        The rounded ratio as a float.
    """
    return calculate_ratio(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not mandatory for the target answer
# ---------------------------------------------------------------------------


@_make_tool
def list_all_maturities_tool() -> List[str]:
    """Return all distinct maturity years present in the database.

    Returns:
        A list of four-digit year strings, e.g. ["2015", "2016"].
    """
    return list_all_maturities()


@_make_tool
def get_total_principal_by_rate_tool(rate_type: str) -> float:
    """Return total principal (millions USD) for a given rate classification.

    Args:
        rate_type: Rate classification such as "Floating" or "Fixed".

    Returns:
        Aggregated principal amount across all instruments of the specified
        rate type.
    """
    return get_total_principal_by_rate(rate_type)


###############################################################################
# Public export: list of tool callables expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_instruments_by_rate_tool,
    get_instrument_ids_by_maturity_year_tool,
    get_description_tool,
    get_principal_amount_tool,
    sum_principal_amounts_tool,
    calculate_ratio_tool,
    list_all_maturities_tool,
    get_total_principal_by_rate_tool,
]
