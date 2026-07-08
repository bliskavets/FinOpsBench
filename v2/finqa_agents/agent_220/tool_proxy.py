from __future__ import annotations

"""tool_proxy.py
=================
A thin shim that exposes the underlying *domain* helpers found in
``tools_augmented.py`` as JSON-function-calling compatible objects for the
*smolagents* framework.

All wrappers are decorated with ``@smolagents.tools.tool`` which turns each
callable into a ``Tool`` instance that can be consumed directly by the
``ToolCallingAgent`` constructed in *agent_runner.py*.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_acquisitions,
    get_acquisition_id_by_target,
    list_components_for_acquisition,
    get_component_id_by_name,
    get_component_amount_for_acquisition,
    get_estimated_purchase_price_for_acquisition,
    list_global_components,
    get_latest_acquisition_total_purchase_price,
)

###############################################################################
# Core tools required for the acquisition-analysis task
###############################################################################


@_make_tool
def list_all_acquisitions_tool() -> List[list]:
    """Return every acquisition held in the synthetic database.

    Returns:
        List[list]: Each inner list contains ``[id, target_name, acquisition_date]``.
    """

    # tuples are JSON-serialisable but we convert to lists for consistency
    return [list(row) for row in list_all_acquisitions()]


@_make_tool
def get_acquisition_id_by_target_tool(target_name: str) -> Optional[int]:
    """Look up an acquisition's primary-key id via its *target name*.

    Args:
        target_name (str): The name of the acquisition target (case-insensitive),
            e.g. "R2 Technology".

    Returns:
        Optional[int]: The acquisition id if found; ``None`` otherwise.
    """

    return get_acquisition_id_by_target(target_name)


@_make_tool
def list_components_for_acquisition_tool(acquisition_id: int) -> List[list]:
    """List all purchase-price allocation components for a given acquisition.

    Args:
        acquisition_id (int): The numeric id of the acquisition obtained from
            ``list_all_acquisitions`` or ``get_acquisition_id_by_target``.

    Returns:
        List[list]: Each inner list is ``[component_name, amount_thousands]``.
    """

    return [list(row) for row in list_components_for_acquisition(acquisition_id)]


@_make_tool
def get_component_id_by_name_tool(component_name: str) -> Optional[int]:
    """Retrieve the global component id for a component description.

    Args:
        component_name (str): Component description such as "goodwill".

    Returns:
        Optional[int]: Component id if found; ``None`` if the name is unknown.
    """

    return get_component_id_by_name(component_name)


@_make_tool
def get_component_amount_for_acquisition_tool(acquisition_id: int, component_id: int) -> int:
    """Return the amount (in thousands of USD) allocated to a component.

    Args:
        acquisition_id (int): The id of the acquisition of interest.
        component_id (int): The id that uniquely identifies the component (from
            ``get_component_id_by_name``).

    Returns:
        int: Amount allocated to the component in **thousands of dollars**. If
        no such mapping exists, the function returns 0.
    """

    return get_component_amount_for_acquisition(acquisition_id, component_id)


@_make_tool
def get_estimated_purchase_price_for_acquisition_tool(acquisition_id: int) -> int:
    """Return the *total* estimated purchase price for an acquisition.

    Args:
        acquisition_id (int): The numeric id of the acquisition.

    Returns:
        int: Estimated purchase price in **thousands of dollars**. If the
        acquisition is unknown the function returns 0.
    """

    return get_estimated_purchase_price_for_acquisition(acquisition_id)


###############################################################################
# Supplementary / distraction tools – not essential for the target question
###############################################################################


@_make_tool
def list_global_components_tool() -> List[str]:
    """Return the master list of component names defined in the system.

    Returns:
        List[str]: Sorted list of unique component descriptions (e.g. "goodwill").
    """

    return list_global_components()


@_make_tool
def get_latest_acquisition_total_purchase_price_tool() -> int:
    """Return the purchase price for the chronologically most-recent deal.

    This is a *decoy* utility that is not required for the optimal plan but
    adds realism and potential distraction for the agent.

    Returns:
        int: Purchase price (in thousands of USD) for the latest acquisition by
        date, or 0 if no acquisitions exist.
    """

    return get_latest_acquisition_total_purchase_price()


###############################################################################
# Public export – list of all tool objects expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_acquisitions_tool,
    get_acquisition_id_by_target_tool,
    list_components_for_acquisition_tool,
    get_component_id_by_name_tool,
    get_component_amount_for_acquisition_tool,
    get_estimated_purchase_price_for_acquisition_tool,
    # Extras
    list_global_components_tool,
    get_latest_acquisition_total_purchase_price_tool,
]
