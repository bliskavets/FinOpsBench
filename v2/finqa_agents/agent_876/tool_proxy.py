from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Bridges the *domain helpers* defined in ``tools_augmented.py`` with the
`smolagents` runtime.  Every callable is wrapped with the
``@smolagents.tools.tool`` decorator so that the agent can invoke it through
function-calling.  All wrapper doc-strings are written in a format that
`smolagents` can parse into JSON-schemas (they contain explicit **Args** and
**Returns** sections for every parameter/return value).

`agent_runner.py` performs::

    from tool_proxy import TOOLS

and forwards this list to ``ToolCallingAgent`` – therefore we expose the exact
set of tools needed by the scenario.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool  # decorator provided by smolagents

# ---------------------------------------------------------------------------
# Import the underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_types,
    get_obligation_id_by_name,
    get_obligation_amount_by_id,
    get_bucketed_breakdown,
    compute_total_of_included_obligations,
    get_published_grand_total,
    list_all_transactions,
    get_company_overview,
)

###############################################################################
# Wrapper functions – exposed to the LLM as tools                             #
###############################################################################


@_make_tool
def list_obligation_types_tool(only_in_total: bool = False) -> List[str]:
    """Return contractual-obligation names.

    Args:
        only_in_total (bool, optional):
            • ``True``  – return **only** those obligations that are flagged
              ``include_in_total = 1`` in the database (these make up the
              company-reported aggregate total).
            • ``False`` – return *all* obligation names including distractors.

    Returns:
        list[str]: Sorted list of obligation names.
    """

    return list_obligation_types(only_in_total)


@_make_tool
def get_obligation_id_by_name_tool(name: str) -> int:
    """Resolve a human-readable obligation *name* to its database *item_id*.

    Args:
        name (str): Obligation name to look up (case-insensitive), e.g.
            ``"long-term debt"``.

    Returns:
        int: Primary-key identifier associated with *name*.
    """

    return get_obligation_id_by_name(name)


@_make_tool
def get_obligation_amount_by_id_tool(item_id: int) -> float:
    """Return the aggregate amount recorded for the given *item_id*.

    Args:
        item_id (int): Identifier previously obtained from
            :pyfunc:`get_obligation_id_by_name_tool`.

    Returns:
        float: Dollar amount **in millions of USD**.
    """

    return get_obligation_amount_by_id(item_id)


@_make_tool
def get_bucketed_breakdown_tool(name: str) -> Dict[str, float]:
    """Return the maturity-bucket breakdown for *name*.

    Args:
        name (str): Obligation name, e.g. ``"fixed rate interest"``.

    Returns:
        dict[str, float]: Mapping ``bucket → amount`` where *bucket* is a label
        such as ``"<1y"`` or ``"1-3y"`` and *amount* is expressed in millions
        of USD.
    """

    return get_bucketed_breakdown(name)


@_make_tool
def compute_total_of_included_obligations_tool() -> float:
    """Compute the grand total across all obligations *included* in reporting.

    Returns:
        float: Aggregate total (millions of USD) computed by summing all rows
        that have ``include_in_total = 1``.
    """

    return compute_total_of_included_obligations()


@_make_tool
def get_published_grand_total_tool() -> float:
    """Return the amount stored in the dedicated ``"total"`` summary row.

    Returns:
        float: Published grand-total figure (millions of USD).
    """

    return get_published_grand_total()

###############################################################################
# Supplementary (distractor) tools                                            #
###############################################################################


@_make_tool
def list_all_transactions_tool(limit: int = 5) -> List[Tuple]:
    """Return arbitrary accounting transactions (unrelated to the main task).

    Args:
        limit (int, optional): Maximum number of transaction rows to return.

    Returns:
        list[tuple]: Each tuple is ``(id, txn_date, description, amount)``.
    """

    return list_all_transactions(limit)


@_make_tool
def get_company_overview_tool() -> Dict[str, str]:
    """Return a minimal overview of the placeholder company.

    Returns:
        dict[str, str]: Keys ``{"ticker", "name"}`` with corresponding values.
    """

    return get_company_overview()

###############################################################################
# Registry consumed by `agent_runner.py`                                      #
###############################################################################

TOOLS = [
    list_obligation_types_tool,
    get_obligation_id_by_name_tool,
    get_obligation_amount_by_id_tool,
    get_bucketed_breakdown_tool,
    compute_total_of_included_obligations_tool,
    get_published_grand_total_tool,
    list_all_transactions_tool,
    get_company_overview_tool,
]

__all__: list[str] = ["TOOLS"]