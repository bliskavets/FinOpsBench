from __future__ import annotations

"""Proxy module that re-exports the **domain functions** contained in
`tools_augmented.py` as *smolagents* compatible tools.

The agent_runner.py script imports the symbol `TOOLS` from this file and feeds
it directly to a `ToolCallingAgent`.  Each function below is therefore
annotated with `@_make_tool`, includes a descriptive docstring (so
*smolagents* can auto-generate JSON schemas) and simply forwards the call to
its underlying implementation.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business logic lives in tools_augmented.py – we just wrap it here
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_components,
    get_component_value,
    compute_difference,
    get_economic_indicators,
)

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year for which *any* tax-benefit data exists.

    Args:
    Returns:
        A sorted list of fiscal years (e.g., ``[2010, 2011, 2012]``).
    """
    return list_available_years()


@_make_tool
def list_components_tool() -> List[str]:
    """Return the canonical component names tracked in the database.

    Args:
    Returns:
        A list of component identifiers such as ``"ending_balance"``.
    """
    return list_components()


@_make_tool
def get_component_value_tool(year: int, component_name: str) -> float:
    """Look up a single component value for the specified fiscal year.

    Args:
        year: Fiscal year of interest (e.g., ``2012``).
        component_name: Name of the component (e.g., ``"ending_balance"``).

    Returns:
        The numeric value stored in the database for that (year, component)
        pair.
    """
    return get_component_value(year, component_name)


@_make_tool
def compute_difference_tool(a: float, b: float) -> float:
    """Compute the arithmetic difference *a − b*.

    Args:
        a: Minuend – the number from which another number is subtracted.
        b: Subtrahend – the number that is to be subtracted.

    Returns:
        The subtraction result ``a - b``.
    """
    return compute_difference(a, b)


@_make_tool
def get_economic_indicators_tool(year: int) -> Dict[str, Any]:
    """Fetch macro-economic indicators (noise tool).

    Args:
        year: Fiscal year (e.g., ``2011``).

    Returns:
        A dictionary with keys ``gdp_growth``, ``inflation`` and
        ``unemployment_rate`` representing synthetic macro-economic data.
    """
    return get_economic_indicators(year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_years_tool,
    list_components_tool,
    get_component_value_tool,
    compute_difference_tool,
    get_economic_indicators_tool,  # optional/decoy – still exposed
]
