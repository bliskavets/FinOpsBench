from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the augmented-database helper functions contained in *tools_augmented.py*
as *smolagents*-compatible tools so that `agent_runner.py` can import a simple
TOOLS list and pass it to a ToolCallingAgent.

Each wrapper does **no extra work** – it merely forwards the call to the
underlying helper and reproduces the original docstring so that the LLM has
access to useful tool descriptions.
"""

from typing import List, Optional, Dict, Any  # noqa: F401 – some types only appear in docstrings

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_disclosure_document_ids,
    get_inventory_note_ids,
    list_metrics_in_note,
    get_metric_amount,
    calculate_percentage_change,
    list_all_metric_names,
    get_commodity_cost_estimate,
    get_excess_current_over_lifo,
)

###############################################################################
#                               CORE TOOLS                                   #
###############################################################################


@_make_tool
def list_disclosure_document_ids_tool(year: int, doc_type: Optional[str] = None) -> List[int]:
    """Return IDs of disclosure documents for the specified fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. 2009).
        doc_type: Optional SEC document type filter such as "10-K".

    Returns:
        List of integer *document_id* values.
    """

    return list_disclosure_document_ids(year, doc_type)


@_make_tool
def get_inventory_note_ids_tool(document_id: int) -> List[int]:
    """Return inventory-note IDs associated with a disclosure document.

    Args:
        document_id: Primary-key from *disclosure_documents* table.

    Returns:
        List of *note_id* integers tied to inventory disclosures.
    """

    return get_inventory_note_ids(document_id)


@_make_tool
def list_metrics_in_note_tool(note_id: int) -> List[str]:
    """List distinct metric names reported within a single inventory note.

    Args:
        note_id: ID from *inventory_notes* table.

    Returns:
        Sorted list of metric-name strings.
    """

    return list_metrics_in_note(note_id)


@_make_tool
def get_metric_amount_tool(note_id: int, metric_name: str) -> float:
    """Fetch the numeric amount (in millions of USD) for *metric_name*.

    Args:
        note_id: Inventory note identifier.
        metric_name: Name of the metric (e.g. "excess_current_over_lifo").

    Returns:
        Floating-point amount in millions of USD.
    """

    return get_metric_amount(note_id, metric_name)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: Most recent period amount.
        old_value: Prior-period amount.

    Returns:
        Percentage change formatted like "720%" (rounded to nearest whole %).
    """

    return calculate_percentage_change(new_value, old_value)


###############################################################################
#                       Supplementary / Distraction tools                    #
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every unique metric name present in the synthetic database.

    Mostly a discovery/helper function – *not strictly required* to solve the
    target question but provided to mimic a realistic, slightly noisy toolbox.
    """

    return list_all_metric_names()


@_make_tool
def get_commodity_cost_estimate_tool(year: int, commodity: str) -> Optional[float]:
    """Retrieve the estimated commodity cost inflation (distractor function).

    Args:
        year: Fiscal year.
        commodity: Commodity description (e.g. "resin").

    Returns:
        Estimated percentage increase or ``None`` if absent.
    """

    return get_commodity_cost_estimate(year, commodity)


@_make_tool
def get_excess_current_over_lifo_tool(year: int) -> float:
    """Convenience wrapper that directly returns the “excess current over LIFO”.

    Args:
        year: Fiscal year of interest.

    Returns:
        Amount in millions of USD.
    """

    return get_excess_current_over_lifo(year)


###############################################################################
#                                TOOL LIST                                   #
###############################################################################

TOOLS = [
    list_disclosure_document_ids_tool,
    get_inventory_note_ids_tool,
    list_metrics_in_note_tool,
    get_metric_amount_tool,
    calculate_percentage_change_tool,
    list_all_metric_names_tool,
    get_commodity_cost_estimate_tool,
    get_excess_current_over_lifo_tool,
]
