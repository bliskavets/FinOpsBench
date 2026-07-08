from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Thin adapter layer that wraps the utility functions defined in
``tools_augmented.py`` with the ``@tool`` decorator provided by the
*smolagents* library so that they can be consumed by
``agent_runner.py`` (or any other client that expects a ``TOOLS``
variable containing *smolagents* ``Tool`` objects).

The *only* purpose of this file is to expose a list called ``TOOLS`` – a
collection of decorated callables – that mirrors the full public API of
``tools_augmented.py``.  No additional logic is introduced here.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_contract_id,
    get_balance_record,
    get_unit_multiplier,
    convert_to_dollars,
    subtract,
    divide,
    get_currency_symbol,
)

###############################################################################
# Wrapper functions – each decorated so that *smolagents* recognises them.
# IMPORTANT:  The doc-strings *must* contain an ``Args`` section covering every
#             parameter, otherwise smolagents will raise a
#             ``DocstringParsingException`` when it attempts to auto-generate a
#             JSON schema for the tool.
###############################################################################


@_make_tool
def find_contract_id_tool(contract_name: str) -> int:
    """Return the internal numeric identifier for a derivative contract.

    Args:
        contract_name: The **full, case-insensitive** name of the contract
            (e.g. "interest rate swaps").

    Returns:
        The SQLite primary-key ``id`` corresponding to the contract.
    """

    return find_contract_id(contract_name)


@_make_tool
def get_balance_record_tool(contract_id: int, year: int) -> List:
    """Retrieve the stored balance *amount* and its *unit code*.

    Args:
        contract_id: The numeric identifier obtained via
            :pyfunc:`find_contract_id_tool`.
        year: Four-digit fiscal year, for example ``2009``.

    Returns:
        A two-element list ``[amount, unit_code]`` where:
            * ``amount`` *(int)*   – the raw number as stored in the DB.
            * ``unit_code`` *(str)* – the storage unit, e.g. "THOUSANDS".
        
        A list (and **not** a tuple) is used because JSON serialisation inside
        *smolagents* handles it more gracefully.
    """

    amount, unit_code = get_balance_record(contract_id, year)  # type: ignore
    return [amount, unit_code]


@_make_tool
def get_unit_multiplier_tool(unit_code: str) -> int:
    """Return the multiplier associated with a storage ``unit_code``.

    Args:
        unit_code: One of ``"ONES"``, ``"THOUSANDS"`` or ``"MILLIONS"`` as
            defined in the database table ``unit_scales``.

    Returns:
        The integer multiplier that converts an *amount* expressed in
        ``unit_code`` to **plain dollars**.  For example, ``"THOUSANDS"``
        → ``1000``.
    """

    return get_unit_multiplier(unit_code)


@_make_tool
def convert_to_dollars_tool(amount: int, unit_code: str) -> int:
    """Convert an *amount* stored with a given unit into absolute dollars.

    Args:
        amount: The raw numeric value as retrieved from the ``balances`` table.
        unit_code: The corresponding storage unit code (e.g. "THOUSANDS").

    Returns:
        The *amount* translated into plain U.S. dollars.
    """

    return convert_to_dollars(amount, unit_code)


@_make_tool
def subtract_tool(value_a: int, value_b: int) -> int:
    """Arithmetic helper that returns ``value_a − value_b``.

    Args:
        value_a: Minuend – the number to subtract *from*.
        value_b: Subtrahend – the number that will be subtracted.

    Returns:
        The algebraic difference of the two inputs.
    """

    return subtract(value_a, value_b)


@_make_tool
def divide_tool(value: int, divisor: int) -> float:
    """Return the floating-point result of ``value / divisor``.

    Args:
        value: Numerator.
        divisor: Denominator **(must be non-zero)**.

    Returns:
        A ``float`` representing the division outcome.
    """

    return divide(value, divisor)


@_make_tool
def get_currency_symbol_tool(currency_code: str) -> str:
    """Return the currency symbol for a given ISO currency code.

    Args:
        currency_code: ISO-4217 currency code such as ``"USD"`` or ``"EUR"``.

    Returns:
        The currency symbol (e.g. ``"$"`` for USD).
    """

    return get_currency_symbol(currency_code)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    find_contract_id_tool,
    get_balance_record_tool,
    get_unit_multiplier_tool,
    convert_to_dollars_tool,
    subtract_tool,
    divide_tool,
    get_currency_symbol_tool,
]
