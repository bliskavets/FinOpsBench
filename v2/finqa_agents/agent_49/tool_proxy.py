from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the exact same collection of *smolagents*-compatible
Tool objects that were wrapped in ``agent.py`` so that **agent_runner.py**
can simply do

    from tool_proxy import TOOLS

and obtain a list of ready-to-use tools.

Each public function below is a *thin* wrapper around the corresponding
implementation found in ``tools_augmented.py``.  The only purpose of these
wrappers is to add the @_make_tool decorator so that *smolagents* can
introspect the signature / docstring and convert them into Tool objects.
"""

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic imported from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rollforward_categories,
    list_years_for_category,
    get_rollforward_value_dollars,
    dollars_to_millions,
    average,
    list_operating_segments,   # distraction
    get_segment_metric,        # distraction
)

###############################################################################
# Wrapper functions – *identical* to those in agent.py                        #
###############################################################################

@_make_tool
def list_rollforward_categories_tool() -> List[str]:
    """Return every distinct roll-forward category name present in the DB.

    Returns:
        A list of category names (e.g. ["beginning_balance", "expense", ...]).
    """
    return list_rollforward_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List the fiscal years that have a value recorded for *category_name*.

    Args:
        category_name: The roll-forward category (e.g. "beginning_balance").

    Returns:
        A list of years sorted descending (e.g. [2017, 2016, 2015]).
    """
    return list_years_for_category(category_name)


@_make_tool
def get_rollforward_value_dollars_tool(year: int, category_name: str) -> int:
    """Fetch the roll-forward amount (in **dollars**) for the given row.

    Args:
        year:          Fiscal year (e.g. 2017).
        category_name: Roll-forward category (e.g. "beginning_balance").

    Returns:
        The numeric value expressed in absolute dollars.
    """
    return get_rollforward_value_dollars(year, category_name)


@_make_tool
def dollars_to_millions_tool(amount_dollars: Union[int, float]) -> float:
    """Convert a dollar figure to millions (rounded to nearest integer).

    Args:
        amount_dollars: Monetary amount in dollars.

    Returns:
        Same amount expressed in millions of dollars.
    """
    return dollars_to_millions(amount_dollars)


@_make_tool
def average_tool(values: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: Sequence of numeric values.

    Returns:
        The average of the supplied numbers.
    """
    return average(values)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (not required for optimal answer)        #
# ---------------------------------------------------------------------------

@_make_tool
def list_operating_segments_tool() -> List[str]:
    """Return the names of all operating segments (mostly irrelevant)."""
    return list_operating_segments()


@_make_tool
def get_segment_metric_tool(segment: str, metric: str) -> float:
    """Retrieve a KPI value for a given *segment* & *metric* (decoy helper).

    Args:
        segment: Operating segment name.
        metric:  Metric identifier (e.g. "NOI").

    Returns:
        Numeric KPI value.
    """
    return get_segment_metric(segment, metric)

###############################################################################
# Export list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_rollforward_categories_tool,
    list_years_for_category_tool,
    get_rollforward_value_dollars_tool,
    dollars_to_millions_tool,
    average_tool,
    list_operating_segments_tool,   # noise
    get_segment_metric_tool,        # noise
]
