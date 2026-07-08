from __future__ import annotations

"""tool_proxy.py – wraps the low-level functions found in tools_augmented.py so
that they can be called by HuggingFace *smolagents*.

Each wrapper is decorated with `@_make_tool`, which auto-generates the JSON
schema that *smolagents* needs.  **Important**: the docstring of every wrapper
must list *all* parameters under an ``Args:`` section; otherwise the library
raises an exception.  The previous version was missing these details for some
arithmetic helpers – this file fixes that.
"""

from typing import List

# ---------------------------------------------------------------------------
# Third-party decorator — provide a no-op fallback when *smolagents* is absent
# (e.g. during static analysis / install time).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover

    def _make_tool(fn=None, /, **_kwargs):  # noqa: D401
        """Stand-in decorator that simply returns the input function unchanged."""

        if fn is None:  # called with arguments – return decorator
            def _decorator(f):  # type: ignore
                return f

            return _decorator
        # called directly as ``@_make_tool``
        return fn

# ---------------------------------------------------------------------------
# Business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after fallback definition
    list_reserve_components,
    get_reserve_component,
    list_quarterly_net_losses,
    sum_numbers,
    add,
    subtract,
    divide,
    multiply,
    convert_millions_to_billions,
)

# ---------------------------------------------------------------------------
# Reserve-related tools
# ---------------------------------------------------------------------------


@_make_tool
def list_reserve_components_tool(year: int, reserve_type: str) -> List[float]:
    """Return reserve component amounts (in billions USD).

    Args:
        year: Fiscal year (e.g. ``2009``).
        reserve_type: Either ``"gross"`` or ``"net"`` (case-insensitive).

    Returns:
        A list of component amounts expressed in **billions of USD**.
    """

    return list_reserve_components(year, reserve_type)


@_make_tool
def get_reserve_component_tool(year: int, reserve_type: str, component: str) -> float:
    """Return a single reserve component.

    Args:
        year: Fiscal year (e.g. ``2009``).
        reserve_type: ``"gross"`` or ``"net"``.
        component: Component name, such as ``"core"`` or ``"A&E"``.

    Returns:
        The requested component expressed in **billions of USD**.
    """

    return get_reserve_component(year, reserve_type, component)


@_make_tool
def list_quarterly_net_losses_tool(year: int) -> List[float]:
    """Return the four quarterly net losses for a given year.

    Args:
        year: Fiscal year (e.g. ``2009``).

    Returns:
        A list with 4 numbers (Q1–Q4) expressed in **millions of USD**.
    """

    return list_quarterly_net_losses(year)


# ---------------------------------------------------------------------------
# Arithmetic helpers – fully documented so *smolagents* can derive JSON schema
# ---------------------------------------------------------------------------


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Sum the supplied numbers.

    Args:
        numbers: List of numeric values.

    Returns:
        The arithmetic sum of ``numbers``.
    """

    return sum_numbers(numbers)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the addition ``a + b``.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The sum of the two inputs.
    """

    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Return the difference ``a - b``.

    Args:
        a: Minuend – the number to subtract **from**.
        b: Subtrahend – the number that is subtracted.

    Returns:
        The result of ``a - b``.
    """

    return subtract(a, b)


@_make_tool
def divide_tool(numerator: float, denominator: float) -> float:
    """Return the quotient ``numerator / denominator``.

    Args:
        numerator: Dividend.
        denominator: Divisor (must be non-zero).

    Returns:
        The division result.
    """

    return divide(numerator, denominator)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Return the product ``a * b``.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        The product of the two inputs.
    """

    return multiply(a, b)


@_make_tool
def convert_millions_to_billions_tool(value_million: float) -> float:
    """Convert an amount from millions to billions.

    Args:
        value_million: Amount expressed in **millions** of USD.

    Returns:
        The same amount expressed in **billions** of USD (i.e. divided by 1,000).
    """

    return convert_millions_to_billions(value_million)


# ---------------------------------------------------------------------------
# Public list of tools consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_reserve_components_tool,
    get_reserve_component_tool,
    list_quarterly_net_losses_tool,
    sum_numbers_tool,
    add_tool,
    subtract_tool,
    divide_tool,
    multiply_tool,
    convert_millions_to_billions_tool,
]
