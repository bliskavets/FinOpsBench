from __future__ import annotations

"""Tool-proxy layer that exposes the raw helper functions implemented in
`tools_augmented.py` to HuggingFace’s *smolagents* runtime.

The agent_runner.py script expects to be able to import a variable called
`TOOLS` which must be a list containing **decorated** callables.  Each callable
must be wrapped with `@smolagents.tools.tool` so that smolagents can auto-
generate the correct JSON-schema that is sent to the LLM when it is deciding
whether to invoke a tool.

Every wrapper below is a very thin pass-through to the underlying helper
function living in *tools_augmented.py*.  No business logic is implemented
here – this file is purely glue code so that users can combine their own agent
logic with the "native" tools that ship with the synthetic environment.
"""

from typing import List, Dict

from tools_augmented import (
    list_all_contract_names,
    get_period_labels_for_contract,
    get_cost_components,
    convert_thousands_to_dollars,
    get_contract_overview,
    list_all_component_types,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                            Tool-wrapper functions                           #
###############################################################################


@_make_tool
def list_all_contract_names_tool() -> List[str]:
    """Return the names of every contract stored in the synthetic database.

    Returns:
        A list of contract names (sorted alphabetically).
    """

    return list_all_contract_names()


@_make_tool
def get_period_labels_for_contract_tool(contract_name: str) -> List[str]:
    """Return all period labels that have cost data for *contract_name*.

    Args:
        contract_name: Exact name of the contract.

    Returns:
        List of period labels, for example ``["2018", "2019", "thereafter"]``.
    """

    return get_period_labels_for_contract(contract_name)


@_make_tool
def get_cost_components_tool(contract_name: str, period_label: str) -> List[Dict[str, int]]:  # type: ignore[type-arg]
    """Return cost components (type & amount) for the (contract, period) pair.

    Args:
        contract_name: The contract’s exact name.
        period_label:  The period bucket label (e.g., "2021" or "thereafter").

    Returns:
        A list of dictionaries with keys ``component_type`` and
        ``amount_thousands`` (amounts expressed *in thousands* of USD).
    """

    return get_cost_components(contract_name, period_label)


@_make_tool
def convert_thousands_to_dollars_tool(amount_in_thousands: int) -> int:
    """Convert a figure expressed *in thousands* into plain dollars.

    Args:
        amount_in_thousands: Amount in thousands of USD (e.g., 150 => 150,000).

    Returns:
        The equivalent amount in whole USD.
    """

    return convert_thousands_to_dollars(amount_in_thousands)


@_make_tool
def get_contract_overview_tool(contract_name: str) -> Dict[str, int]:  # type: ignore[type-arg]
    """Return meta-information about a contract (no monetary totals).

    Args:
        contract_name: The contract name.

    Returns:
        Dictionary with keys ``number_of_periods`` and ``number_of_components``.
    """

    return get_contract_overview(contract_name)


@_make_tool
def list_all_component_types_tool() -> List[str]:
    """List every distinct component_type stored in the dataset.

    Returns:
        A list of unique component-type strings.
    """

    return list_all_component_types()

###############################################################################
#                                TOOLS list                                   #
###############################################################################

TOOLS = [
    list_all_contract_names_tool,
    get_period_labels_for_contract_tool,
    get_cost_components_tool,
    convert_thousands_to_dollars_tool,
    get_contract_overview_tool,
    list_all_component_types_tool,
]
