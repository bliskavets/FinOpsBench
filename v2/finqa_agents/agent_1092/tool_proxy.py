from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes **all** database / maths helpers implemented in
``tools_augmented.py`` to *smolagents* by decorating thin wrapper
functions with the ``@tool`` decorator (aliased here as ``_make_tool``).
The wrappers exist solely so that *smolagents* can auto-generate JSON
schemas for function-calling.

After import, the list ``TOOLS`` contains every public tool that an agent
may invoke.  `agent_runner.py` imports this list directly.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Concrete business-logic functions live in ``tools_augmented.py``
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_liability_types,
    get_liability_type_id,
    fetch_liability_balance_million,
    get_unit_multiplier,
    subtract_numbers,
    multiply_numbers,
    get_liability_note,
)

###############################################################################
#                            Wrapper definitions                              #
###############################################################################


@_make_tool
def list_all_liability_types_tool() -> List[Tuple[int, str]]:  # noqa: D401
    """Return every liability type stored in the synthetic database.

    Returns:
        A list of (id, name) tuples for all liability types.
    """

    return list_all_liability_types()


@_make_tool
def get_liability_type_id_tool(liability_name: str) -> Optional[int]:
    """Resolve the internal identifier for the given liability name.

    Args:
        liability_name: Human-readable name (case-insensitive), e.g. "Asset Retirement Obligation".

    Returns:
        The primary-key id if the liability exists, otherwise ``None``.
    """

    return get_liability_type_id(liability_name)


@_make_tool
def fetch_liability_balance_million_tool(liability_type_id: int, year: int) -> Optional[float]:
    """Retrieve the 31-Dec balance (in millions USD) for a liability.

    Args:
        liability_type_id: Id obtained from ``get_liability_type_id_tool``.
        year: Four-digit fiscal year (e.g., 2003).

    Returns:
        Balance in millions of USD, or ``None`` when unavailable.
    """

    return fetch_liability_balance_million(liability_type_id, year)


@_make_tool
def get_unit_multiplier_tool(unit: str) -> Optional[float]:
    """Return the numeric multiplier associated with a unit label.

    Args:
        unit: Keyword such as "million_usd" or "thousand_usd".

    Returns:
        The multiplier, or ``None`` if the unit is unknown.
    """

    return get_unit_multiplier(unit)


@_make_tool
def subtract_numbers_tool(value_later: float, value_earlier: float) -> float:
    """Compute ``value_later − value_earlier``.

    Args:
        value_later: Numeric value for the later period.
        value_earlier: Numeric value for the earlier period.

    Returns:
        The arithmetic difference expressed in the same units.
    """

    return subtract_numbers(value_later, value_earlier)


@_make_tool
def multiply_numbers_tool(value: float, multiplier: float) -> float:
    """Return the product ``value × multiplier``.

    Args:
        value: Base numeric value.
        multiplier: Factor by which to multiply *value*.

    Returns:
        The product as a float.
    """

    return multiply_numbers(value, multiplier)


@_make_tool
def get_liability_note_tool(liability_type_id: int) -> str:
    """Return a narrative note for the selected liability (distractor).

    Args:
        liability_type_id: Internal id of the liability.

    Returns:
        Narrative text – not required for numeric reasoning.
    """

    return get_liability_note(liability_type_id)


# ---------------------------------------------------------------------------
# Aggregate into the list expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_liability_types_tool,
    get_liability_type_id_tool,
    fetch_liability_balance_million_tool,
    get_unit_multiplier_tool,
    subtract_numbers_tool,
    multiply_numbers_tool,
    get_liability_note_tool,  # optional / distractor
]
