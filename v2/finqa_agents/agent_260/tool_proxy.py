from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
smolagents-compatible tools.  Each wrapper is decorated with
``@_make_tool`` which auto-generates the JSON schema that OpenAI’s function
calling interface (and therefore *smolagents*) requires.

The only adjustment from the first attempt is to avoid the ``typing.Any`` type
in function signatures because the OpenAI schema does **not** recognise it.
Instead we declare generic ``dict`` objects for inputs / outputs that are JSON
objects, which produces a valid schema.
"""

from typing import List, Dict  # noqa: F401 – Dict may be used by callers

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    filter_instruments_by_year,
    get_instrument_ids_linked_to_proceeds,
    get_proceeds_amount,
    list_available_proceeds_categories,
    list_instruments_by_interest_type,
    list_random_instruments,
    sum_instrument_amounts,
)

###############################################################################
# Core tools required for the reasoning path
###############################################################################


@_make_tool
def list_instruments_by_interest_type_tool(interest_type: str) -> List[dict]:
    """Return every debt instrument whose *interest_type* matches the string.

    Args:
        interest_type: Interest type to filter by (e.g. "floating", "fixed").

    Returns:
        A list of dictionaries – one per instrument – each containing the keys
        ``id``, ``description``, ``maturity_year`` and ``amount_millions``.
    """

    return list_instruments_by_interest_type(interest_type)


@_make_tool
def filter_instruments_by_year_tool(instruments: List[dict], years: List[int]) -> List[dict]:
    """Filter *instruments*, keeping only those whose maturity year is in *years*.

    Args:
        instruments: List obtained from another tool (each element is a dict).
        years: Target maturity years, e.g. ``[2015, 2016]``.

    Returns:
        A sub-list of *instruments* whose ``maturity_year`` is contained in *years*.
    """

    return filter_instruments_by_year(instruments, years)


@_make_tool
def sum_instrument_amounts_tool(instruments: List[dict]) -> float:
    """Sum the ``amount_millions`` fields for the supplied instruments list.

    Args:
        instruments: List of instrument dictionaries.

    Returns:
        Total notional amount (float, in millions of USD). Returns 0.0 if the
        list is empty.
    """

    return sum_instrument_amounts(instruments)


@_make_tool
def get_proceeds_amount_tool(category: str) -> float:
    """Return the *amount_millions* recorded for a proceeds *category*.

    Args:
        category: Name of the proceeds bucket, e.g. "net proceeds".

    Returns:
        Amount in millions of USD stored for the given category.
    """

    return get_proceeds_amount(category)


@_make_tool
def get_instrument_ids_linked_to_proceeds_tool(category: str) -> List[int]:
    """Return IDs of instruments that contribute to the named proceeds *category*.

    Args:
        category: Proceeds category to inspect – typically "net proceeds".

    Returns:
        A list of ``debt_instruments.id`` values linked to that proceeds row.
    """

    return get_instrument_ids_linked_to_proceeds(category)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute *(part / whole × 100)* and return it as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator.
        precision: Decimal places to round to (default 2).

    Returns:
        Percentage string, e.g. "37.81%".
    """

    return calculate_percentage(part, whole, precision)

###############################################################################
# Supplementary / exploration tools (not required for the optimal plan)
###############################################################################


@_make_tool
def list_random_instruments_tool(limit: int = 5) -> List[dict]:
    """Return *limit* random debt instruments – purely for exploration.

    Args:
        limit: Number of random instruments to fetch (default 5).

    Returns:
        A list of instrument dicts.
    """

    return list_random_instruments(limit)


@_make_tool
def list_available_proceeds_categories_tool() -> List[str]:
    """List every proceeds category currently stored in the database.

    Returns:
        A list of proceeds category names, e.g. ["net proceeds", "gross proceeds"].
    """

    return list_available_proceeds_categories()

###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools
    list_instruments_by_interest_type_tool,
    filter_instruments_by_year_tool,
    sum_instrument_amounts_tool,
    get_proceeds_amount_tool,
    get_instrument_ids_linked_to_proceeds_tool,
    calculate_percentage_tool,
    # Optional / distractor tools
    list_random_instruments_tool,
    list_available_proceeds_categories_tool,
]
