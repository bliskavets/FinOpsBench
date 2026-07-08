from __future__ import annotations

"""tool_proxy.py – Expose the domain helpers in *tools_augmented.py* as
`smolagents`-compatible tools so that `agent_runner.py` can import a single
`TOOLS` list and hand it to the LLM agent.

Each wrapper simply delegates to its underlying implementation, but is
annotated with the `@tool` decorator so that smol-agents can derive the JSON
schema required for function-calling models (e.g. OpenAI, Anthropic).
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_acquisition_ids_by_target,
    get_total_consideration_thousands,
    get_allocation_amount_thousands,
    sum_amounts,
    calculate_percentage,
    list_intangible_breakdown,
    list_allocation_line_items,
    get_average_amort_years_for_intangibles,
)

###############################################################################
# Core tool wrappers – these are needed to compute the final answer
###############################################################################


@_make_tool
def find_acquisition_ids_by_target_tool(target_company: str) -> List[int]:
    """Return acquisition-ID(s) whose *target_company* matches the supplied name.

    Args:
        target_company: Exact (case-insensitive) name of the company that was
            acquired (e.g., "SpringSoft").

    Returns:
        A list of integer IDs.  Multiple values can be returned if more than
        one acquisition shares the same target company.
    """
    return find_acquisition_ids_by_target(target_company)


@_make_tool
def get_total_consideration_thousands_tool(acquisition_id: int) -> int:
    """Return the total purchase consideration for a given acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition in the database.

    Returns:
        Total purchase consideration expressed in *thousands* of U.S. dollars.
    """
    return get_total_consideration_thousands(acquisition_id)


@_make_tool
def get_allocation_amount_thousands_tool(acquisition_id: int, line_item: str) -> int:
    """Fetch the amount assigned to a specific purchase-price-allocation line item.

    Args:
        acquisition_id: Database ID of the acquisition.
        line_item: Name of the allocation line item (e.g., "goodwill",
            "identifiable_intangibles_assets_acquired").  Case-insensitive.

    Returns:
        Amount (in thousands of USD) recorded for the requested line item.
    """
    return get_allocation_amount_thousands(acquisition_id, line_item)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: List of integer values that share the same unit of measure.

    Returns:
        The summed value.
    """
    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_tool(part: int, whole: int) -> str:
    """Compute `part / whole` and express it as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator – must be non-zero.

    Returns:
        Rounded percentage followed by a percent sign (e.g., "85%").
    """
    return calculate_percentage(part, whole)

###############################################################################
# Supplementary / distraction tools – not strictly required for the answer
###############################################################################


@_make_tool
def list_intangible_breakdown_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """Provide a granular breakdown of identifiable intangible assets.

    Args:
        acquisition_id: Database ID of the acquisition.

    Returns:
        A list of dicts with keys ``intang_type``, ``amort_years`` and
        ``amount_thousands``.
    """
    return list_intangible_breakdown(acquisition_id)


@_make_tool
def list_allocation_line_items_tool(acquisition_id: int) -> List[str]:
    """List every allocation line-item descriptor for an acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition.

    Returns:
        A list of line-item names present in the allocation table.
    """
    return list_allocation_line_items(acquisition_id)


@_make_tool
def get_average_amort_years_for_intangibles_tool(acquisition_id: int) -> float:
    """Return the average amortisation period (years) for an acquisition’s intangibles.

    Args:
        acquisition_id: Database ID of the acquisition.

    Returns:
        Weighted-average amortisation period expressed in years.
    """
    return get_average_amort_years_for_intangibles(acquisition_id)

###############################################################################
# Export list -----------------------------------------------------------------
###############################################################################

TOOLS = [
    find_acquisition_ids_by_target_tool,
    get_total_consideration_thousands_tool,
    get_allocation_amount_thousands_tool,
    sum_amounts_tool,
    calculate_percentage_tool,
    # Distractors
    list_intangible_breakdown_tool,
    list_allocation_line_items_tool,
    get_average_amort_years_for_intangibles_tool,
]
