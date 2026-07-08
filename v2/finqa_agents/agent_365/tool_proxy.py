from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This file exposes the exact same capabilities that exist in *tools_augmented*.
Each function is wrapped with the `@_make_tool` decorator provided by the
*smolagents* package so that the LLM can discover and invoke them during
reasoning.  The public surface that `agent_runner.py` relies on is a single
variable named **TOOLS** – a list containing all decorated callables.

**Important**:  *smolagents* validates every tool's docstring and derives an
OpenAI-compatible JSON-schema from it.  Therefore *every* parameter and the
return value must be documented in the docstring.  The previous version of
this file failed that requirement which led to a
`DocstringParsingException`.  The docstrings below now follow the style that
*smolagents* expects (Args/Returns sections).
"""

from typing import List

# ---------------------------------------------------------------------------
# Import the business-logic helpers that actually touch the SQLite database or
# perform arithmetic.  These are kept separate from the thin wrappers that are
# decorated with @_make_tool below.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_gross_operating_lease_payment,
    get_sublease_income,
    compute_net_operating_lease_payment,
    subtract_values,
    # Decoy / distraction utilities – still surfaced so the list mirrors the
    # original environment exactly.
    get_capital_lease_payment,
    add_values,
)

# The decorator that converts an ordinary Python function into a *smolagents*
# Tool object.
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
#                              Core wrappers                                  #
###############################################################################

@_make_tool
def get_gross_operating_lease_payment_tool(year: int) -> int:  # noqa: D401
    """Return *gross* operating-lease rental expense for a specific fiscal year.

    Args:
        year: Four-digit fiscal year (e.g., ``2008``).

    Returns:
        Gross rental payment for that year, expressed in **millions of USD**.
    """

    return get_gross_operating_lease_payment(year)


@_make_tool
def get_sublease_income_tool(year: int) -> int:  # noqa: D401
    """Return sublease rental income that offsets gross rent for a year.

    Args:
        year: Four-digit fiscal year (e.g., ``2009``).

    Returns:
        Sublease rental income for the given year, in **millions of USD**.
    """

    return get_sublease_income(year)


@_make_tool
def compute_net_operating_lease_payment_tool(  # noqa: D401,E501
    gross_payment: int, sublease_income: int
) -> int:
    """Compute *net* operating-lease payment for a given year.

    Args:
        gross_payment: Gross operating-lease expense (millions USD).
        sublease_income: Sublease rental income that offsets the gross amount (millions USD).

    Returns:
        Net operating-lease payment, defined as ``gross_payment - sublease_income`` (millions USD).
    """

    return compute_net_operating_lease_payment(gross_payment, sublease_income)


@_make_tool
def subtract_values_tool(a: int, b: int) -> int:  # noqa: D401
    """Return the arithmetic difference ``a - b``.

    Args:
        a: Minuend – the number from which *b* will be subtracted.
        b: Subtrahend – the number to subtract from *a*.

    Returns:
        Result of the subtraction ``a - b``.
    """

    return subtract_values(a, b)

###############################################################################
#                          Decoy / distraction tools                          #
###############################################################################

@_make_tool
def get_capital_lease_payment_tool(year: int) -> int:  # noqa: D401
    """Return capital-lease payment for a year (irrelevant to the main task).

    Args:
        year: Four-digit fiscal year.

    Returns:
        Capital-lease payment in millions of USD.
    """

    return get_capital_lease_payment(year)


@_make_tool
def add_values_tool(a: int, b: int) -> int:  # noqa: D401
    """Return the arithmetic sum ``a + b``.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        Sum of the two input numbers.
    """

    return add_values(a, b)

# ---------------------------------------------------------------------------
# Public list of tool objects – this is what *agent_runner.py* imports.
# ---------------------------------------------------------------------------

TOOLS: List = [
    get_gross_operating_lease_payment_tool,
    get_sublease_income_tool,
    compute_net_operating_lease_payment_tool,
    subtract_values_tool,
    # Decoys (kept at the end; order not important)
    get_capital_lease_payment_tool,
    add_values_tool,
]
