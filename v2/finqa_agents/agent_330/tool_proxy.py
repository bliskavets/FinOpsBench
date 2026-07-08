from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Wrap the *domain* helper functions defined in ``tools_augmented.py`` with
`@_make_tool` so that HuggingFace's *smolagents* library can expose them to the
LLM.  The resulting decorated callables are collected in the **TOOLS** list,
which `agent_runner.py` imports when instantiating the agent.
"""

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    fetch_tax_component_value,
    list_tax_components,
    calculate_sum,
    calculate_difference,
    format_percentage,
    fetch_tax_adjustment_impact,
    list_tax_adjustments,
)

###############################################################################
# Core tools (required for the optimal reasoning path)                        #
###############################################################################


@_make_tool
def fetch_tax_component_value_tool(year: int, component: str) -> float:
    """Return the percentage value of a single tax-rate *component*.

    Args:
        year: Calendar year of interest (e.g., ``2003``).
        component: Component label – for example ``"statutory"`` or
            ``"foreign_ops"``.

    Returns:
        The numeric percentage value (e.g., ``35.0`` for 35.0%).
    """

    return fetch_tax_component_value(year, component)


@_make_tool
def list_tax_components_tool(year: int) -> Dict[str, float]:
    """Return a mapping ``{component: pct_value}`` for the specified *year*.

    Args:
        year: Calendar year (e.g., ``2002``).

    Returns:
        Dictionary where keys are component names and values are percentages.
    """

    return list_tax_components(year)


@_make_tool
def calculate_sum_tool(values: List[Union[int, float]]) -> float:  # noqa: D401
    """Return the arithmetic *sum* of the supplied *values*.

    Args:
        values: List of numeric values (percentage points).

    Returns:
        The sum of *values* as a floating-point number.
    """

    return calculate_sum(values)


@_make_tool
def calculate_difference_tool(current: Union[int, float], previous: Union[int, float]) -> float:
    """Compute *current − previous*.

    A negative result indicates a decrease.

    Args:
        current: The more recent value.
        previous: The baseline value to subtract.

    Returns:
        Signed difference between *current* and *previous*.
    """

    return calculate_difference(current, previous)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* like ``"-5.5%"``.

    Args:
        value: Numeric value expressed in percentage points.
        decimals: Number of digits after the decimal place (default ``1``).

    Returns:
        Percentage string suitable for human-readable output.
    """

    return format_percentage(value, decimals)

###############################################################################
# Supplementary / decoy tools – NOT needed for the shortest solution path     #
###############################################################################


@_make_tool
def fetch_tax_adjustment_impact_tool(year: int, adj_code: str) -> float:
    """Return the *pct_impact* of a specified tax adjustment (decoy).

    Args:
        year: Calendar year.
        adj_code: Adjustment code (e.g., ``"UK_SUPP"``).

    Returns:
        Impact expressed in percentage points.
    """

    return fetch_tax_adjustment_impact(year, adj_code)


@_make_tool
def list_tax_adjustments_tool(year: int) -> List[dict]:
    """List all tax adjustments recorded for *year* (decoy).

    Args:
        year: Calendar year.

    Returns:
        A list of dictionaries, each describing an adjustment.
    """

    return list_tax_adjustments(year)

###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    fetch_tax_component_value_tool,
    list_tax_components_tool,
    calculate_sum_tool,
    calculate_difference_tool,
    format_percentage_tool,
    # Decoys
    fetch_tax_adjustment_impact_tool,
    list_tax_adjustments_tool,
]
