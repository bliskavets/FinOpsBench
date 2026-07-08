from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers from *tools_augmented.py* as **smolagents** compatible
functions.  Each wrapper is decorated with `@_make_tool` so the agent can call
it.  IMPORTANT:  *smolagents* parses docstrings to build the JSON schema that
is sent to the LLM.  Therefore **every argument** appearing in a function’s
signature must also be documented in the docstring under an ``Args:`` section.
If any parameter is missing, smolagents raises a ``DocstringParsingException``.

The list of exposed tools is collected in the variable ``TOOLS`` so that
``agent_runner.py`` can simply do:

    from tool_proxy import TOOLS

and pass that list to the ``ToolCallingAgent`` constructor.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_acquisitions,
    get_total_consideration_millions,
    list_payment_methods,
    get_payment_amount_millions,
    list_consideration_components,
    get_component_amount_millions,
)

###############################################################################
# Core tools – directly needed for solving the Greenline cash-percentage task #
###############################################################################


@_make_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of every acquisition.

    Args:
    Returns:
        A list of acquisition names present in the synthetic finance DB.
    """

    return list_all_acquisitions()


@_make_tool
def get_total_consideration_millions_tool(acquisition_name: str) -> float:
    """Return the aggregate consideration (in *millions* USD) for the deal.

    Args:
        acquisition_name: Exact (case-insensitive) name of the acquisition
            target as stored in the database.
    Returns:
        Total purchase price expressed in millions of U.S. dollars.
    """

    return get_total_consideration_millions(acquisition_name)


@_make_tool
def list_payment_methods_tool(acquisition_name: str) -> List[str]:
    """List the distinct payment *method* labels used in the acquisition.

    Args:
        acquisition_name: Exact (case-insensitive) name of the acquisition
            target.
    Returns:
        A list of payment method strings such as ``["cash", "stock", ...]``.
    """

    return list_payment_methods(acquisition_name)


@_make_tool
def get_payment_amount_millions_tool(acquisition_name: str, method: str) -> float:
    """Return the dollar amount settled via *method* for the acquisition.

    Args:
        acquisition_name: Name of the acquisition target (case-insensitive).
        method: Payment method label, e.g. ``"cash"`` or ``"stock"``.
    Returns:
        Amount in millions of U.S. dollars that was paid using *method*.
    """

    return get_payment_amount_millions(acquisition_name, method)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution    #
###############################################################################


@_make_tool
def list_consideration_components_tool(acquisition_name: str) -> List[str]:
    """Return the accounting component names recorded for the acquisition.

    Args:
        acquisition_name: Name of the acquisition target (case-insensitive).
    Returns:
        A list of component names, e.g. ``["goodwill", "cash", ...]``.
    """

    return list_consideration_components(acquisition_name)


@_make_tool
def get_component_amount_millions_tool(acquisition_name: str, component_name: str) -> float:
    """Return the amount (in *millions* USD) of the specified component.

    Args:
        acquisition_name: Acquisition target name (case-insensitive).
        component_name: Component label exactly as stored in the DB, e.g.
            ``"goodwill"``.
    Returns:
        The monetary value of *component_name* expressed in millions of U.S.
        dollars.
    """

    return get_component_amount_millions(acquisition_name, component_name)

# ---------------------------------------------------------------------------
# The list that *agent_runner.py* expects to import                           
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_acquisitions_tool,
    get_total_consideration_millions_tool,
    list_payment_methods_tool,
    get_payment_amount_millions_tool,
    list_consideration_components_tool,
    get_component_amount_millions_tool,
]
