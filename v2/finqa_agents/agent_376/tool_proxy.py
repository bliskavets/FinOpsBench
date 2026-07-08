from __future__ import annotations

"""Tool proxy that exposes the augmented synthetic-finance helpers to *smolagents*.

This module simply wraps the pure Python helper functions defined in
``tools_augmented.py`` with the ``@tool`` decorator shipped with the
*smolagents* library.  The decorated callables are gathered in the global
``TOOLS`` list so that *agent_runner.py* can import and pass them to the
``ToolCallingAgent``.
"""

from typing import List, Dict

from tools_augmented import (
    search_obligation_types,
    list_years_with_balance,
    get_december31_balance,
    get_june30_balance,
    average,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper functions – each real helper is exposed as a *smolagents* tool
###############################################################################


@_make_tool
def search_obligation_types_tool(keyword: str) -> List[Dict[str, str]]:  # noqa: D401
    """Return obligation categories whose *display_name* contains *keyword*.

    Args:
        keyword: Free-text search term (e.g., "commercial mortgage").
    Returns:
        A list of dicts with keys ``code`` and ``display_name``.
    """
    return search_obligation_types(keyword)


@_make_tool
def list_years_with_balance_tool(code: str) -> List[int]:
    """List years for which *any* balance record exists for *code*.

    Args:
        code: Obligation code such as "CMRO".
    Returns:
        Years (descending order) for which a balance exists.
    """
    return list_years_with_balance(code)


@_make_tool
def get_december31_balance_tool(code: str, year: int) -> float:  # noqa: D401
    """Return the December-31 balance (in millions) for ``code`` and ``year``.

    Args:
        code: Obligation code (e.g., "CMRO").
        year: Four-digit calendar year (e.g., 2014).
    Returns:
        Balance in millions of USD.
    """
    return get_december31_balance(code, year)


@_make_tool
def get_june30_balance_tool(code: str, year: int) -> float:
    """Return the June-30 balance (in millions) for ``code`` and ``year``.

    Included mainly to add some extra (potentially distracting) capability.

    Args:
        code: Obligation code (e.g., "CMRO").
        year: Four-digit calendar year.
    Returns:
        Balance in millions of USD as of 30-June of *year*.
    """
    return get_june30_balance(code, year)


@_make_tool
def average_tool(numbers: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: List of numeric values.
    Returns:
        The average of the supplied numbers.
    """
    return average(numbers)

###############################################################################
# Public registry expected by *agent_runner.py*
###############################################################################

TOOLS = [
    search_obligation_types_tool,
    list_years_with_balance_tool,
    get_december31_balance_tool,
    get_june30_balance_tool,
    average_tool,
]
