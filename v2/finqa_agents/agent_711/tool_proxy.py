from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------
Expose the exact same helper functions found in *tools_augmented.py* to the
*smolagents* runtime so that `agent_runner.py` can build a `ToolCallingAgent`.

Each function is wrapped with the `@tool` decorator provided by *smolagents*
so it carries the JSON-schema metadata required for automatic tool calling.
The wrapped callables are collected into the public ``TOOLS`` list which
`agent_runner.py` imports.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_ci_aliases,
    get_component_id_from_alias,
    get_balance_by_component_id,
    calculate_net_change,
    list_financial_metrics,
)

###############################################################################
# Wrapper functions – one per helper in *tools_augmented.py*                  #
###############################################################################


@_make_tool
def list_all_ci_aliases_tool() -> List[str]:
    """Return every alias present in ``ci_component_aliases``.

    Useful as an exploratory call so the agent can discover which components
    exist before drilling down further.
    """

    return list_all_ci_aliases()


@_make_tool
def get_component_id_from_alias_tool(alias: str) -> int:
    """Translate a human-friendly alias into its numeric ``component_id``.

    Args:
        alias: Alias string, e.g. ``"other_uci"``.

    Returns:
        The integer id associated with the alias.
    """

    return get_component_id_from_alias(alias)


@_make_tool
def get_balance_by_component_id_tool(component_id: int, year: int) -> int:
    """Return the year-end balance (in USD millions) for a component/year pair.

    Args:
        component_id: Numeric id obtained from ``get_component_id_from_alias``.
        year: Fiscal year (e.g. 2001).

    Returns:
        Balance expressed in *millions* of USD.
    """

    return get_balance_by_component_id(component_id, year)


@_make_tool
def calculate_net_change_tool(later_amount: int, earlier_amount: int) -> int:
    """Compute ``later_amount – earlier_amount``.

    Args:
        later_amount: Balance for the later year.
        earlier_amount: Balance for the earlier year.

    Returns:
        The arithmetic difference between the two amounts.
    """

    return calculate_net_change(later_amount, earlier_amount)


# Red-herring / exploratory tool --------------------------------------------
@_make_tool
def list_financial_metrics_tool(year: int) -> Dict[str, float]:
    """Return assorted financial ratios for the requested fiscal year.

    This information is *not* required to answer the primary question but is
    exposed to increase the agent's action space.

    Args:
        year: Fiscal year (e.g. 2001).

    Returns:
        Mapping from metric name to value.
    """

    return list_financial_metrics(year)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_all_ci_aliases_tool,
    get_component_id_from_alias_tool,
    get_balance_by_component_id_tool,
    calculate_net_change_tool,
    list_financial_metrics_tool,  # distraction tool
]
