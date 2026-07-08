from __future__ import annotations

"""tool_proxy.py – bridges the raw helper functions in *tools_augmented.py*
with the JSON-schema aware Tool objects expected by *smolagents*.

Each public helper is wrapped with the @_make_tool decorator so that the
agent_runner.py script can simply import `TOOLS` and obtain a ready-made list
of Tool instances.
"""

from typing import List

from tools_augmented import (
    resolve_instrument_id,
    get_carrying_amount,
    get_fair_value,
    compute_unrealized_gain,
    list_all_instruments,
    get_average_carrying_amount,
    get_total_notional_for_derivatives,
)

from smolagents.tools import tool as _make_tool

################################################################################
# Primary tools – required for the optimal solution
################################################################################

@_make_tool
def resolve_instrument_id_tool(name_or_alias: str) -> int:  # noqa: D401
    """Resolve a human-readable instrument *name* (or alias) to its unique id.

    Args:
        name_or_alias: Any recognised name or alias, e.g. "long-term debt" or
            "lt debt".

    Returns:
        The canonical ``instrument_id`` to be used with the other tools.
    """
    return resolve_instrument_id(name_or_alias)


@_make_tool
def get_carrying_amount_tool(instrument_id: int, year: int) -> float:  # noqa: D401
    """Return the *carrying amount* (in millions USD) for an instrument & year.

    Args:
        instrument_id: Identifier obtained via ``resolve_instrument_id_tool``.
        year: Fiscal year (e.g., 2006).

    Returns:
        Carrying amount in millions of dollars.
    """
    return get_carrying_amount(instrument_id, year)


@_make_tool
def get_fair_value_tool(instrument_id: int, year: int) -> float:  # noqa: D401
    """Return the *fair value* (in millions USD) for an instrument & year.

    Args:
        instrument_id: Identifier obtained via ``resolve_instrument_id_tool``.
        year: Fiscal year (e.g., 2006).

    Returns:
        Fair value in millions of dollars.
    """
    return get_fair_value(instrument_id, year)


@_make_tool
def compute_unrealized_gain_tool(fair_value: float, carrying_amount: float) -> float:  # noqa: D401
    """Compute unrealised gain as ``fair_value - carrying_amount``.

    Args:
        fair_value: Fair value in millions of USD.
        carrying_amount: Carrying amount in millions of USD.

    Returns:
        Unrealised gain rounded to one decimal place (millions USD).
    """
    return compute_unrealized_gain(fair_value, carrying_amount)

################################################################################
# Supplementary / distractor tools – *not* required for the core answer
################################################################################

@_make_tool
def list_all_instruments_tool() -> List[str]:  # noqa: D401
    """List the *names* of all instruments contained in the database.

    Args:
    Returns:
        A list of instrument names (strings). Mostly a distractor.
    """
    return list_all_instruments()


@_make_tool
def get_average_carrying_amount_tool(instrument_id: int, start_year: int, end_year: int) -> float:  # noqa: D401
    """Return average carrying amount across a year range (auxiliary helper).

    Args:
        instrument_id: Identifier from ``resolve_instrument_id_tool``.
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).

    Returns:
        Average carrying amount (millions USD) rounded to two decimals.
    """
    return get_average_carrying_amount(instrument_id, start_year, end_year)


@_make_tool
def get_total_notional_for_derivatives_tool(instrument_id: int) -> float:  # noqa: D401
    """Return the *total notional* of derivative contracts for an instrument.

    Args:
        instrument_id: Identifier from ``resolve_instrument_id_tool``.

    Returns:
        Total notional amount (millions USD). Purely a distractor.
    """
    return get_total_notional_for_derivatives(instrument_id)

################################################################################
# Export – the list expected by agent_runner.py
################################################################################

TOOLS = [
    resolve_instrument_id_tool,
    get_carrying_amount_tool,
    get_fair_value_tool,
    compute_unrealized_gain_tool,
    list_all_instruments_tool,
    get_average_carrying_amount_tool,
    get_total_notional_for_derivatives_tool,
]
