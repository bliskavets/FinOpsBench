from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the tools that a *smolagents* ``ToolCallingAgent`` can invoke.

Every function registered in the public ``TOOLS`` list is wrapped with the
``@tool`` decorator shipped with *smolagents*.  The decorator requires a
well-formed numpy-style (or Google-style) docstring so that it can derive a
JSON schema for the OpenAI function-calling interface.  **Each argument** must
be documented; otherwise an exception is raised when the module is imported –
exactly the stack-trace we observed earlier.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    agreements_status_summary,
    filter_agreements,
    get_coverage_layers_for_agreement,
    list_agreements_for_year,
    peek_agreement_description,
    total_coverage_from_layers,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################

@_make_tool
def list_agreements_for_year_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return **all** reinsurance agreements executed during *year*.

    Args:
        year (int): Calendar year, e.g. ``2014``.

    Returns:
        List[Dict[str, Any]]: One dictionary per row in the ``agreements``
        table containing the raw columns (``id``, ``agreement_date``, …).
    """

    return list_agreements_for_year(year)


@_make_tool
def get_secured_agreements_for_year_tool(
    year: int,
    *,
    counterparty: Optional[str] = None,
) -> List[Dict[str, Any]]:  # noqa: D401
    """Return agreements from *year* whose ``status`` equals ``'secured'``.

    Args:
        year (int): Calendar year, e.g. ``2014``.
        counterparty (str, optional): If supplied, further restrict results to
            the specified counter-party (exact match).

    Returns:
        List[Dict[str, Any]]: Agreement dictionaries that satisfy the
        filtering criteria.
    """

    agreements = list_agreements_for_year(year)
    return filter_agreements(agreements, status="secured", counterparty=counterparty)


@_make_tool
def get_coverage_layers_for_agreement_tool(agreement_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Fetch every coverage layer linked to *agreement_id*.

    Args:
        agreement_id (int): Primary-key from the ``agreements`` table.

    Returns:
        List[Dict[str, Any]]: One dictionary per row in the ``coverage_layers``
        table for the specified agreement.
    """

    return get_coverage_layers_for_agreement(agreement_id)


@_make_tool
def get_total_coverage_for_agreement_tool(agreement_id: int) -> int:  # noqa: D401
    """Return the **total** coverage (in thousands) for a single agreement.

    Args:
        agreement_id (int): Agreement identifier whose coverage should be
            aggregated.

    Returns:
        int: Sum of ``coverage_thousand`` across *all* layers that belong to
        the agreement.
    """

    layers = get_coverage_layers_for_agreement(agreement_id)
    return total_coverage_from_layers(layers)


@_make_tool
def sum_int_list_tool(numbers: List[int]) -> int:  # noqa: D401
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): A list containing integer values.

    Returns:
        int: The sum of all integers present in *numbers*.
    """

    return sum(numbers)

###############################################################################
#                  Supplementary / potentially distracting tools             #
###############################################################################

@_make_tool
def agreements_status_summary_tool(year: int) -> Dict[str, int]:  # noqa: D401
    """Return a mapping of *status* ➔ count for agreements in *year*.

    Args:
        year (int): Calendar year for which to build the summary (e.g.
            ``2014``).

    Returns:
        Dict[str, int]: Keys are status strings (``'secured'``, ``'pending'`` …)
        and values are the number of agreements in that status.
    """

    return agreements_status_summary(year)


@_make_tool
def peek_agreement_description_tool(agreement_id: int) -> str:  # noqa: D401
    """Return the free-text *description* for a single agreement.

    Args:
        agreement_id (int): Primary-key identifier of the agreement whose
            description should be retrieved.

    Returns:
        str: The ``description`` column from the ``agreements`` table.  If the
        id does not exist, an empty string is returned.
    """

    return peek_agreement_description(agreement_id)


# ---------------------------------------------------------------------------
# Public tool registry expected by agent_runner.py                            
# ---------------------------------------------------------------------------
TOOLS = [
    list_agreements_for_year_tool,
    get_secured_agreements_for_year_tool,
    get_coverage_layers_for_agreement_tool,
    get_total_coverage_for_agreement_tool,
    sum_int_list_tool,
    agreements_status_summary_tool,
    peek_agreement_description_tool,
]
