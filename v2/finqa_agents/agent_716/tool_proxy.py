from __future__ import annotations

"""tool_proxy.py

Expose the augmented-database helpers from *tools_augmented.py* as
smolagents-compatible callable tools so that *agent_runner.py* can import a
single ``TOOLS`` list.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# Domain-specific helpers -----------------------------------------------------
from tools_augmented import (
    list_metric_types,
    get_metric_id,
    list_shift_magnitudes,
    list_years_for_metric,
    get_impact_amount,
    # deliberately exported distractors
    get_average_impact,
    get_metric_description,
)

###############################################################################
#                               Wrappers                                      #
###############################################################################
# NOTE:
# The @_make_tool decorator generates a JSON schema from the docstring.  Each
# parameter therefore needs an explicit entry under an "Args:" section; omit a
# parameter and schema generation will fail at runtime.
###############################################################################


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return every metric name stored in the synthetic finance database."""

    return list_metric_types()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric's *name* into its numeric identifier.

    Args:
        metric_name: Human-readable name of the metric (e.g. "DVA Sensitivity").
    """

    return get_metric_id(metric_name)


@_make_tool
def list_shift_magnitudes_tool(metric_id: int) -> List[int]:
    """List all parallel-shift magnitudes (in basis points) available for a metric.

    Args:
        metric_id: Numeric identifier returned by ``get_metric_id_tool``.
    """

    return list_shift_magnitudes(metric_id)


@_make_tool
def list_years_for_metric_tool(
    metric_id: int, shift_bp: Optional[int] = None
) -> List[int]:
    """Return calendar years containing data for the specified metric.

    Args:
        metric_id: Numeric identifier of the metric.
        shift_bp: If provided, restrict search to this parallel shift (bps).
    """

    return list_years_for_metric(metric_id, shift_bp)


@_make_tool
def get_impact_amount_tool(metric_id: int, year: int, shift_bp: int = 1) -> float:
    """Fetch the dollar impact (in millions USD) for a (metric, year, shift) tuple.

    Args:
        metric_id: Numeric identifier of the metric.
        year: Calendar year (e.g. 2010).
        shift_bp: Size of the parallel credit-curve shift in basis points.
    """

    return get_impact_amount(metric_id, year, shift_bp)


# --------------------------  Distractor tools  ------------------------------

@_make_tool
def get_average_impact_tool(metric_id: int, shift_bp: int = 1) -> float:
    """Return the arithmetic mean impact across *all* years for the metric.

    Args:
        metric_id: Numeric identifier of the metric.
        shift_bp: Parallel shift (basis points). Defaults to **1**.
    """

    return get_average_impact(metric_id, shift_bp)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Retrieve the long-form description of a metric.

    Args:
        metric_name: Human-readable name of the metric.
    """

    return get_metric_description(metric_name)


###############################################################################
#                              Export list                                    #
###############################################################################

TOOLS = [
    list_metric_types_tool,
    get_metric_id_tool,
    list_shift_magnitudes_tool,
    list_years_for_metric_tool,
    get_impact_amount_tool,
    # distractions
    get_average_impact_tool,
    get_metric_description_tool,
]
