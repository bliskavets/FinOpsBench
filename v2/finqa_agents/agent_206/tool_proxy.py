from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions defined in *tools_augmented.py* as
LLM-callable tools compatible with the **smolagents** framework.  Each helper
is wrapped with the `@tool` decorator and re-exported via the global `TOOLS`
list so that *agent_runner.py* can import and pass them to the agent.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_asset_names,
    get_asset_id,
    get_latest_valuation,
    get_all_valuations,
    get_useful_life_years,
    compute_straight_line_amortisation,
    list_divisions,
    get_asset_division_allocations,
)

###############################################################################
# Primary tools required to solve the amortisation question
###############################################################################


@_make_tool
def list_asset_names_tool() -> List[str]:
    """Return an alphabetically sorted list with the names of all intangible assets.

    Args:
        None
    Returns:
        List[str]: Alphabetically sorted asset names stored in the finance DB.
    """

    return list_asset_names()


@_make_tool
def get_asset_id_tool(asset_name: str) -> int:
    """Translate an *asset_name* into its internal numeric identifier.

    Args:
        asset_name (str): Human-readable asset name (case-insensitive).
    Returns:
        int: Numeric *asset_id* used by other tools.
    """

    return get_asset_id(asset_name)


@_make_tool
def get_latest_valuation_tool(asset_id: int) -> Tuple[str, float]:
    """Fetch the most recent valuation for the specified asset.

    Args:
        asset_id (int): Internal numeric identifier.
    Returns:
        Tuple[str, float]: (ISO valuation date, fair_value_thousands) where the
        amount is in **thousands of USD**.
    """

    return get_latest_valuation(asset_id)


@_make_tool
def get_all_valuations_tool(asset_id: int) -> List[Tuple[str, float]]:
    """Return every historical valuation entry (date, amount) for the asset.

    Args:
        asset_id (int): Internal numeric identifier for the asset whose
            valuation history should be retrieved.
    Returns:
        List[Tuple[str, float]]: A list of ``(ISO valuation date,
        fair_value_thousands)`` tuples sorted by date ascending.
    """

    return get_all_valuations(asset_id)


@_make_tool
def get_useful_life_years_tool(asset_id: int) -> float:
    """Return the useful economic life in years assigned to the asset.

    Args:
        asset_id (int): Numeric identifier for the asset.
    Returns:
        float: Useful life expressed in **years**.
    """

    return get_useful_life_years(asset_id)


@_make_tool
def compute_straight_line_amortisation_tool(
    fair_value_thousands: float, *, useful_life_years: float
) -> float:
    """Compute the annual straight-line amortisation expense.

    Args:
        fair_value_thousands (float): Carrying value expressed in **thousands of USD**.
        useful_life_years (float): Useful life in **years**.
    Returns:
        float: Annual amortisation expense (thousands USD).
    """

    return compute_straight_line_amortisation(fair_value_thousands, useful_life_years)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the names of all corporate divisions (irrelevant to amortisation).

    Args:
        None
    Returns:
        List[str]: Division names.
    """

    return list_divisions()


@_make_tool
def get_asset_division_allocations_tool(asset_id: int) -> List[Tuple[str, float]]:
    """Return (division_name, allocation_percentage) pairs for the asset.

    Args:
        asset_id (int): Numeric identifier for the asset.
    Returns:
        List[Tuple[str, float]]: Each tuple contains ``division_name`` and the
        percentage allocation of the asset’s fair value attributed to that
        division.
    """

    return get_asset_division_allocations(asset_id)

###############################################################################
# Public export – this is what *agent_runner.py* imports
###############################################################################

TOOLS = [
    list_asset_names_tool,
    get_asset_id_tool,
    get_latest_valuation_tool,
    get_all_valuations_tool,
    get_useful_life_years_tool,
    compute_straight_line_amortisation_tool,
    # Distraction tools
    list_divisions_tool,
    get_asset_division_allocations_tool,
]
