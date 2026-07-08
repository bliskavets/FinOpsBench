from __future__ import annotations

"""tool_proxy.py
This module exposes the financial-domain helper functions found in
``tools_augmented.py`` as *smolagents* tools so that
``agent_runner.py`` can import and pass them to a ``ToolCallingAgent``.

Each wrapper simply forwards the call to the underlying implementation and is
decorated with ``@_make_tool`` so the agent can invoke it via the normal
JSON-tool-calling mechanism supported by OpenAI-style chat models.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain logic implemented in the synthetic environment's tool library
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_position_type_id,
    get_classification_stage_id,
    get_position_value_by_id,
    compute_average,
    get_unallocated_reclassified_loss,  # distractor
)

###############################################################################
#                                WRAPPERS                                     #
###############################################################################


@_make_tool
def list_fiscal_years_tool(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive ascending list of fiscal year labels.

    Args:
        start_year: First fiscal year in the range (e.g., 2017).
        end_year:   Last fiscal year in the range (e.g., 2019).
    Returns:
        List of integers representing fiscal years from *start_year* through *end_year*.
    """
    return list_fiscal_years(start_year, end_year)


@_make_tool
def get_position_type_id_tool(position_type_name: str) -> int:
    """Translate a position-type name to its internal identifier.

    Args:
        position_type_name: Human-readable label, e.g. ``"net_loss_reclassified"``.
    Returns:
        Integer identifier from the ``position_type`` table.
    """
    return get_position_type_id(position_type_name)


@_make_tool
def get_classification_stage_id_tool(stage_name: str) -> int:
    """Translate a classification-stage name to its internal identifier.

    Args:
        stage_name: Human-readable label, e.g. ``"segment_operating_profit"``.
    Returns:
        Integer identifier from the ``classification_stage`` table.
    """
    return get_classification_stage_id(stage_name)


@_make_tool
def get_position_value_by_id_tool(
    year_label: int, position_type_id: int, classification_stage_id: int
) -> float:
    """Look up the monetary value (in millions USD) for the specified tuple.

    Args:
        year_label: Fiscal year label (e.g., 2018).
        position_type_id: Result of ``get_position_type_id``.
        classification_stage_id: Result of ``get_classification_stage_id``.
    Returns:
        Monetary amount (millions of dollars) stored in the database.
    """
    return get_position_value_by_id(year_label, position_type_id, classification_stage_id)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a non-empty list of floats.

    Args:
        numbers: Sequence of numeric values.
    Returns:
        Arithmetic mean of ``numbers``.
    """
    return compute_average(numbers)


# ---------------------------------------------------------------------------
#  Distractor / supplementary tool (not needed for optimal reasoning path)
# ---------------------------------------------------------------------------


@_make_tool
def get_unallocated_reclassified_loss_tool(year_label: int) -> float:
    """Return the net loss while still in unallocated corporate items.

    Args:
        year_label: Fiscal year (e.g., 2019).
    Returns:
        Loss amount in millions of USD.  This metric is *not* asked for in the
        final question, but is provided to increase environment realism.
    """
    return get_unallocated_reclassified_loss(year_label)


###############################################################################
#                            TOOL REGISTRY                                    #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    get_position_type_id_tool,
    get_classification_stage_id_tool,
    get_position_value_by_id_tool,
    compute_average_tool,
    get_unallocated_reclassified_loss_tool,  # distraction
]
