"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the *domain* tools (implemented in ``tools_augmented.py``) to the
*smolagents* runtime used by ``agent_runner.py``.

Each wrapper below is decorated with ``@_make_tool`` so that smolagents can
recognise and invoke it.  The wrappers do *nothing* except forward the call to
the underlying implementation from ``tools_augmented.py``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level implementations (already provided in the environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_investing_components,
    convert_millions_to_billions,
    calculate_signed_amount,
    get_net_investing_cash_flow,
    absolute_value,
    calculate_percentage_change,
    format_as_percentage,
    # --- decoys / distraction ---------------------------------------------
    list_financing_components,
    get_net_financing_cash_flow,
)

###############################################################################
# Wrapper helpers – the ONLY public surface that smolagents will see          #
###############################################################################

@_make_tool
def list_investing_components_tool(year: int) -> List[Dict[str, Any]]:
    """Return every investing cash-flow component for a given fiscal year.

    Args:
        year (int): Fiscal year (e.g. ``2010``).

    Returns:
        List[Dict[str, Any]]: Each dict contains::
            {
                "component": <str>,       # descriptive name
                "direction": "inflow" | "outflow",
                "amount_millions": <float>
            }
    """
    return list_investing_components(year)


@_make_tool
def convert_millions_to_billions_tool(value_millions: float) -> float:
    """Convert *millions* ➜ *billions* of U.S. dollars.

    Args:
        value_millions (float): Amount expressed in millions.

    Returns:
        float: Equivalent amount in billions.
    """
    return convert_millions_to_billions(value_millions)


@_make_tool
def calculate_signed_amount_tool(value_millions: float, direction: str) -> float:
    """Apply sign based on *direction* and convert to billions.

    Args:
        value_millions (float): Absolute magnitude in millions of USD.
        direction (str): Either ``"inflow"`` (positive) or ``"outflow"`` (negative).

    Returns:
        float: Signed amount in billions.
    """
    return calculate_signed_amount(value_millions, direction)


@_make_tool
def get_net_investing_cash_flow_tool(year: int) -> float:
    """Return the *net* investing cash-flow for ``year`` in billions USD.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Net investing cash-flow (negative ⇒ cash *used*).
    """
    return get_net_investing_cash_flow(year)


@_make_tool
def absolute_value_tool(value: float) -> float:
    """Return ``abs(value)``.

    Args:
        value (float): Numeric input.

    Returns:
        float: Absolute value.
    """
    return absolute_value(value)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change: (new − old) / old × 100.

    Args:
        new_value (float): More recent value.
        old_value (float): Baseline value.

    Returns:
        float: Percentage change.
    """
    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format a number as a percentage string.

    Args:
        value (float): Numeric percentage (e.g., ``31.25``).
        decimals (int, optional): Decimal places. Defaults to ``2``.

    Returns:
        str: Formatted percentage, e.g., ``"31.25%"``.
    """
    return format_as_percentage(value, decimals)

# ---------------------------------------------------------------------------
# Decoy / distraction tools (not needed for the optimal solution)            
# ---------------------------------------------------------------------------

@_make_tool
def list_financing_components_tool(year: int) -> List[Dict[str, Any]]:
    """Return financing cash-flow components for *year* (for noise).

    Args:
        year (int): Fiscal year.

    Returns:
        List[Dict[str, Any]]: Financing components.
    """
    return list_financing_components(year)


@_make_tool
def get_net_financing_cash_flow_tool(year: int) -> float:
    """Return net financing cash-flow for *year* (noise).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Net financing cash-flow (in a different scale).
    """
    return get_net_financing_cash_flow(year)

# ---------------------------------------------------------------------------
# Export list expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_investing_components_tool,
    convert_millions_to_billions_tool,
    calculate_signed_amount_tool,
    get_net_investing_cash_flow_tool,
    absolute_value_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    # -- decoys ------------------------------------------------------------
    list_financing_components_tool,
    get_net_financing_cash_flow_tool,
]
