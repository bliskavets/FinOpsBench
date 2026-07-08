from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public *smolagents*-compatible wrappers around the helpers in
``tools_augmented.py``.

Each wrapper is decorated with ``@_make_tool`` so that the
``ToolCallingAgent`` discovered by *agent_runner.py* can serialize the
signature, arguments, and return-type into OpenAI-function-calling format.
The wrappers are collected into the ``TOOLS`` list that is imported by
``agent_runner.py``.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers                                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_for_acquirer,
    get_acquisition_id_by_target,
    get_total_estimated_purchase_price,
    list_allocation_components,
    get_component_amount,
    compute_goodwill_percentage,
    get_average_goodwill_ratio_for_acquirer,
)

###############################################################################
# Tool wrappers – each has a **fully-specified docstring** so that the        #
# smolagents docstring parser can build a JSON schema without errors.         #
###############################################################################


@_make_tool
def list_acquisitions_for_acquirer_tool(acquirer_name: str) -> List[Dict[str, Any]]:
    """Return basic information on every acquisition carried out by an acquirer.

    Args:
        acquirer_name: The corporate name of the acquiring company (for
            example, "Hologic").  The comparison is case-insensitive.

    Returns:
        A list of dictionaries.  Each dictionary contains the following keys:
        ``id`` (int), ``target_company`` (str) and ``acquisition_date``
        (ISO-8601 string).
    """

    return list_acquisitions_for_acquirer(acquirer_name)


@_make_tool
def get_acquisition_id_by_target_tool(target_company: str) -> int:
    """Return the primary-key identifier of an acquisition.

    Args:
        target_company: Name of the *target* company (case-insensitive), e.g.
            "AEG".

    Returns:
        int: The numerical ``id`` of the acquisition record that matches
        *target_company*.
    """

    return get_acquisition_id_by_target(target_company)


@_make_tool
def get_total_estimated_purchase_price_tool(acquisition_id: int) -> float:
    """Return the total estimated purchase price for an acquisition.

    Args:
        acquisition_id: Primary-key ``id`` of the acquisition whose purchase
            price should be fetched.

    Returns:
        float: Total estimated purchase price expressed in *thousands* of the
        underlying currency.
    """

    return get_total_estimated_purchase_price(acquisition_id)


@_make_tool
def list_allocation_components_tool(acquisition_id: int) -> List[str]:
    """List the component names present in a purchase-price allocation.

    Args:
        acquisition_id: Primary-key ``id`` of the acquisition.

    Returns:
        List[str]: Alphabetically sorted component names that appear in the
        purchase-price allocation of the acquisition.
    """

    return list_allocation_components(acquisition_id)


@_make_tool
def get_component_amount_tool(acquisition_id: int, component_name: str) -> float:
    """Return the monetary amount assigned to a component inside an acquisition.

    Args:
        acquisition_id: Primary-key ``id`` of the acquisition.
        component_name: The component whose amount should be retrieved, e.g.
            "Goodwill".

    Returns:
        float: Amount attributed to *component_name* (units: thousands of
        currency).
    """

    return get_component_amount(acquisition_id, component_name)


# Convenience / shortcut wrappers -------------------------------------------


@_make_tool
def compute_goodwill_percentage_tool(acquisition_id: int) -> float:
    """Compute the goodwill share of a purchase price in one call.

    Args:
        acquisition_id: Primary-key ``id`` of the acquisition.

    Returns:
        float: (Goodwill ÷ total purchase price) × 100 for the acquisition.
    """

    return compute_goodwill_percentage(acquisition_id)


@_make_tool
def get_average_goodwill_ratio_for_acquirer_tool(acquirer_name: str) -> float:
    """Return the average goodwill percentage across all acquisitions of an acquirer.

    Args:
        acquirer_name: Corporate name of the acquiring company.

    Returns:
        float: Mean goodwill percentage (in percent units) across all
        acquisitions made by *acquirer_name*.
    """

    return get_average_goodwill_ratio_for_acquirer(acquirer_name)


###############################################################################
# Registry imported by *agent_runner.py*                                     #
###############################################################################

TOOLS = [
    list_acquisitions_for_acquirer_tool,
    get_acquisition_id_by_target_tool,
    get_total_estimated_purchase_price_tool,
    list_allocation_components_tool,
    get_component_amount_tool,
    compute_goodwill_percentage_tool,
    get_average_goodwill_ratio_for_acquirer_tool,
]
