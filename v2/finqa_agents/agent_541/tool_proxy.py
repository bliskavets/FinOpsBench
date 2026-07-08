from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes a *TOOLS* list containing callables that wrap the raw
helpers defined in ``tools_augmented.py`` with the ``@_make_tool`` decorator
from *smolagents*.  The wrappers provide JSON-schema-compatible signatures and
Google-style docstrings so that *smolagents* can automatically generate the
OpenAI function-calling schemas.

The set of tools mirrors the public helper functions exported by
``tools_augmented.py`` – nothing more, nothing less – thereby guaranteeing that
`agent_runner.py` can import ``TOOLS`` and construct a fully-functional
``ToolCallingAgent``.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_segments,
    get_segment_id,
    get_yearly_amount,
    get_quarterly_amount,
    compute_percentage_change,
    calculate_variation_between_percentages,
    get_total_yearly_amount,
    get_random_industry_benchmark,
)

################################################################################
# Core task-relevant tools
################################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of every operating segment currently stored in the DB.

    Returns:
        List[str]: Alphabetically-sorted list of active segment names.
    """

    return list_all_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a human-readable segment name into its numeric identifier.

    Args:
        segment_name (str): The exact (or case-insensitive) name of the segment.

    Returns:
        int: Primary-key ``segment_id`` for *segment_name*.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_yearly_amount_tool(segment_identifier: Union[int, str], year: int) -> float:
    """Retrieve the yearly amount for a given segment and fiscal year.

    Args:
        segment_identifier (Union[int, str]): Segment name **or** numeric ID.
        year (int): Calendar year, e.g. ``2015``.

    Returns:
        float: Amount recorded in **thousands of USD**.
    """

    return get_yearly_amount(segment_identifier, year)


@_make_tool
def get_quarterly_amount_tool(segment_name: str, year: int, quarter: int) -> float:
    """Fetch a single quarterly amount (mainly a distractor for this task).

    Args:
        segment_name (str): Segment's human-readable name.
        year (int): Fiscal year.
        quarter (int): Quarter index (1-4).

    Returns:
        float: Quarterly figure (thousands USD).
    """

    return get_quarterly_amount(segment_name, year, quarter)


@_make_tool
def compute_percentage_change_tool(start_amount: float, end_amount: float) -> float:
    """Compute the percentage change between two monetary values.

    Args:
        start_amount (float): Baseline value (*denominator*).
        end_amount (float): Comparative value (*numerator*).

    Returns:
        float: ``(end − start) / start * 100``  – negative ⇒ decrease.
    """

    return compute_percentage_change(start_amount, end_amount)


@_make_tool
def calculate_variation_between_percentages_tool(pct_a: float, pct_b: float) -> float:
    """Return the absolute difference between two percentage figures.

    Args:
        pct_a (float): First percentage (e.g., ``-3.5``).
        pct_b (float): Second percentage.

    Returns:
        float: ``|pct_a − pct_b|`` expressed in percentage points.
    """

    return calculate_variation_between_percentages(pct_a, pct_b)

################################################################################
# Supplementary / distraction tools – not required for optimal reasoning
################################################################################


@_make_tool
def get_total_yearly_amount_tool(year: int) -> float:
    """Return the consolidated amount across *all* segments for a given year.

    Args:
        year (int): Fiscal year of interest.

    Returns:
        float: Grand total (thousands USD).
    """

    return get_total_yearly_amount(year)


@_make_tool
def get_random_industry_benchmark_tool(metric_name: str) -> float:
    """Provide a fabricated benchmark figure for the supplied metric name.

    This is intentionally irrelevant to answering the core question but is
    offered to test an agent's judgment.

    Args:
        metric_name (str): Arbitrary label that seeds the pseudo-random output.

    Returns:
        float: Deterministic pseudo-random value (in percent).
    """

    return get_random_industry_benchmark(metric_name)

################################################################################
# Aggregated tool list expected by agent_runner.py
################################################################################

TOOLS = [
    list_all_segments_tool,
    get_segment_id_tool,
    get_yearly_amount_tool,
    get_quarterly_amount_tool,
    compute_percentage_change_tool,
    calculate_variation_between_percentages_tool,
    get_total_yearly_amount_tool,
    get_random_industry_benchmark_tool,
]