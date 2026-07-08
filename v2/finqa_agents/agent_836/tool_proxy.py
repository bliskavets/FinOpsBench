from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the database-access helpers defined in *tools_augmented.py* as
*smolagents* tools so that `agent_runner.py` can build a ToolCallingAgent
using **only** this module.

Every wrapper strictly forwards to its counterpart in *tools_augmented.py* –
the sole purpose is to attach the `@tool` decorator which lets *smolagents*
introspect the signature / docstring and build the JSON schema required for
function-calling LLMs.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_rate_alias,
    get_economic_report,
    get_rate_ids_for_report,
    filter_rate_ids_by_type,
    get_rate_value,
    compute_difference,
    list_available_rate_types,
    get_random_economic_headline,
)

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def resolve_rate_alias_tool(alias: str) -> str:
    """Return the canonical identifier for an interest-rate *alias*.

    Args:
        alias: Human-readable description of a rate type (e.g. "risk-free interest rate").

    Returns:
        The canonical identifier used internally in the database (e.g. "risk_free").
    """
    return resolve_rate_alias(alias)


@_make_tool
def get_economic_report_tool(year: int) -> Dict[str, str]:
    """Fetch the metadata for the economic report of **year**.

    Args:
        year: Calendar year of the report (e.g. 2016).

    Returns:
        A dictionary with keys ``report_id, title, released_on, year``.
    """
    return get_economic_report(year)


@_make_tool
def get_rate_ids_for_report_tool(report_id: int) -> List[int]:
    """List all *rate_id* values linked to a given economic report.

    Args:
        report_id: Primary-key identifier of the economic report.

    Returns:
        A list of integer rate identifiers.
    """
    return get_rate_ids_for_report(report_id)


@_make_tool
def filter_rate_ids_by_type_tool(rate_ids: List[int], canonical_type: str) -> List[int]:
    """Filter ``rate_ids`` keeping only those whose *rate_type* equals **canonical_type**.

    Args:
        rate_ids: Collection of rate identifiers to filter.
        canonical_type: Canonical rate type to retain (e.g. "risk_free").

    Returns:
        Sub-list of ``rate_ids`` whose associated rate_type matches ``canonical_type``.
    """
    return filter_rate_ids_by_type(rate_ids, canonical_type)


@_make_tool
def get_rate_value_tool(rate_id: int) -> float:
    """Return the numeric percentage value for the provided *rate_id*.

    Args:
        rate_id: Primary-key identifier of an interest-rate row.

    Returns:
        The rate value (e.g. 1.15 meaning 1.15%).
    """
    return get_rate_value(rate_id)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Compute the absolute difference ``|value_a − value_b|``.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.

    Returns:
        Absolute difference between the two numbers.
    """
    return compute_difference(value_a, value_b)


# ─────────────────────────────── Distractor tools ───────────────────────────────

@_make_tool
def list_available_rate_types_tool() -> List[str]:
    """Return every distinct rate type stored in the database.

    This helper is *not* required to answer the benchmark question; it merely
    enlarges the visible action space.

    Returns:
        List of canonical rate-type strings.
    """
    return list_available_rate_types()


@_make_tool
def get_random_economic_headline_tool(year: int) -> str:
    """Return the headline of the economic report for **year** (decoy tool).

    Args:
        year: Calendar year.

    Returns:
        A headline string.
    """
    return get_random_economic_headline(year)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    resolve_rate_alias_tool,
    get_economic_report_tool,
    get_rate_ids_for_report_tool,
    filter_rate_ids_by_type_tool,
    get_rate_value_tool,
    compute_difference_tool,
    list_available_rate_types_tool,
    get_random_economic_headline_tool,
]
