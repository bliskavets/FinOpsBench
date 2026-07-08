from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the same set of domain-level helper functions found in
``tools_augmented.py`` but wrapped with HuggingFace *smolagents*’
``@tool`` decorator so they can be invoked by a ``ToolCallingAgent``.

agent_runner.py imports a module-level variable called ``TOOLS`` – a list that
must contain the decorated callables.  Each wrapper is a very thin shim that
forwards directly to the underlying helper in ``tools_augmented.py``.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_award_types,
    list_end_of_year_balances,
    filter_balances_by_award_type,
    compute_percentage_change,
)

###############################################################################
# Wrapped tool functions                                                      #
###############################################################################


@_make_tool
def list_award_types_tool() -> List[str]:  # type: ignore
    """Return the names of every award type stored in the database.

    Args:
        None
    Returns:
        A list of award-type names (strings) sorted alphabetically.
    """

    return list_award_types()


@_make_tool
def list_end_of_year_balances_tool(year: int) -> Dict[str, int]:  # type: ignore
    """Retrieve all *end-of-year* share balances for a single fiscal year.

    Args:
        year: Fiscal year of interest (e.g., ``2013``).

    Returns:
        A mapping of *award-type name* → *balance in thousands of shares* for
        the supplied year.
    """

    return list_end_of_year_balances(year)


@_make_tool
def filter_balances_by_award_type_tool(
    balances: Dict[str, int],
    award_type_name: str,
) -> int:  # type: ignore
    """Extract the balance for a single award type from a balance dictionary.

    Args:
        balances: Dictionary produced by ``list_end_of_year_balances_tool``.
        award_type_name: Exact award-type name to isolate.

    Returns:
        The numeric balance (in thousands) corresponding to *award_type_name*.
    """

    return filter_balances_by_award_type(balances, award_type_name)


@_make_tool
def compute_percentage_change_tool(initial_value: int, final_value: int) -> str:  # type: ignore
    """Compute the percentage change from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric value.
        final_value: Ending numeric value.

    Returns:
        Percentage change formatted with one decimal place followed by a
        trailing ``%`` sign.  A negative value indicates a decrease.
    """

    return compute_percentage_change(initial_value, final_value)


###############################################################################
# List of tools to be imported by agent_runner.py                             #
###############################################################################

TOOLS = [
    list_award_types_tool,
    list_end_of_year_balances_tool,
    filter_balances_by_award_type_tool,
    compute_percentage_change_tool,
]
