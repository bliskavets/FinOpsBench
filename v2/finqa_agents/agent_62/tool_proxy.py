from __future__ import annotations

"""Proxy module that surfaces the domain-specific functions found in
``tools_augmented.py`` as *smolagents* tools.

The :pymod:`agent_runner` script expects to ``import TOOLS`` from this file.
Each element of *TOOLS* must therefore be a **callable already decorated**
with :pyfunc:`smolagents.tools.tool`, which turns a vanilla Python function
into an object that the *smolagents* runtime understands when building the
JSON schema sent to the LLM.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* domain helpers (not yet wrapped for smolagents)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_targets,
    list_monetary_components,
    get_component_amount,
    is_component_included_in_purchase_price,
    compute_total_purchase_price,
    get_reporting_segment,
    get_acquisition_date,
    list_targets_by_segment,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so that the agent can invoke them
# ---------------------------------------------------------------------------

@_make_tool
def list_acquisition_targets_tool() -> List[str]:
    """Return the alphabetically-sorted list of acquisition target names.

    Returns:
        List[str]: Every acquisition target stored in the synthetic finance
            database.
    """

    return list_acquisition_targets()


@_make_tool
def list_monetary_components_tool(target: str) -> List[str]:
    """List the monetary *component* labels for an acquisition *target*.

    Args:
        target (str): Name of the acquisition target (e.g., "Sentinelle Medical").

    Returns:
        List[str]: Component labels such as "Cash Payment", "Contingent
            Consideration", etc., sorted case-insensitively.
    """

    return list_monetary_components(target)


@_make_tool
def get_component_amount_tool(target: str, component_name: str) -> float:
    """Fetch the amount (in thousands of USD) tied to a purchase-price component.

    Args:
        target (str): Acquisition target name.
        component_name (str): Exact component label (case-insensitive).

    Returns:
        float: Monetary amount expressed in **thousands of U.S. dollars**.
    """

    return get_component_amount(target, component_name)


@_make_tool
def is_component_included_in_purchase_price_tool(component_name: str) -> bool:
    """State whether *component_name* is counted toward the purchase price.

    Args:
        component_name (str): Component label to evaluate.

    Returns:
        bool: ``True`` if the component is included in the purchase price,
            otherwise ``False``.
    """

    return is_component_included_in_purchase_price(component_name)


@_make_tool
def compute_total_purchase_price_tool(target: str) -> float:
    """Compute the total purchase price for an acquisition *target*.

    Args:
        target (str): Acquisition target name.

    Returns:
        float: Aggregate purchase price in **thousands of U.S. dollars** after
            summing all qualifying components.
    """

    return compute_total_purchase_price(target)


# ───────────────────────── Supplementary / informational tools ──────────────

@_make_tool
def get_reporting_segment_tool(target: str) -> str:
    """Return the reporting segment associated with an acquisition *target*.

    Args:
        target (str): Acquisition target name.

    Returns:
        str: Segment name (e.g., "Breast Health").
    """

    return get_reporting_segment(target)


@_make_tool
def get_acquisition_date_tool(target: str) -> str:
    """Return the ISO-formatted closing date for an acquisition *target*.

    Args:
        target (str): Acquisition target name.

    Returns:
        str: Date string in the ``YYYY-MM-DD`` format.
    """

    return get_acquisition_date(target)


@_make_tool
def list_targets_by_segment_tool(segment: str) -> List[str]:
    """List acquisition targets that belong to a *reporting segment*.

    Args:
        segment (str): Segment name to filter by.

    Returns:
        List[str]: Alphabetically-sorted target names found within the
            specified reporting segment.
    """

    return list_targets_by_segment(segment)


# ---------------------------------------------------------------------------
# Public registry consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_acquisition_targets_tool,
    list_monetary_components_tool,
    get_component_amount_tool,
    is_component_included_in_purchase_price_tool,
    compute_total_purchase_price_tool,
    get_reporting_segment_tool,
    get_acquisition_date_tool,
    list_targets_by_segment_tool,
]
