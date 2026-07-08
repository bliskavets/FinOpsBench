from __future__ import annotations

"""tool_proxy.py – exposes the domain-specific helpers in *tools_augmented.py*
through HuggingFace *smolagents* Tool wrappers so that `agent_runner.py` can
import a single `TOOLS` list and pass it to the LLM agent.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_entity_id,
    fetch_cumulative_return_for_entity,
    compute_roi,
    format_percentage,
    # optional / distractor helpers
    list_entities_in_sector,
    fetch_benchmark_id,
    fetch_cumulative_return_for_benchmark,
)

###############################################################################
#                           TOOL WRAPPERS                                     #
###############################################################################
# Every function below is a very thin wrapper around the real implementation   #
# imported from *tools_augmented.py*.  The only purpose of the wrapper is to   #
# attach the @_make_tool decorator so that smolagents can auto-generate the    #
# JSON schema required for function-calling.                                   #
###############################################################################


@_make_tool
def fetch_entity_id_tool(entity_name: str) -> int:
    """Return the internal identifier (entity_id) for a company.

    Args:
        entity_name: Official company name (case-insensitive), e.g. "State Street Corporation".

    Returns:
        Integer primary-key taken from the ``entities`` table.
    """

    return fetch_entity_id(entity_name)


@_make_tool
def fetch_cumulative_return_for_entity_tool(entity_id: int, year: int) -> float:
    """Get the cumulative shareholder-return figure (base 100) for a company/year.

    Args:
        entity_id: Identifier obtained via ``fetch_entity_id``.
        year: Calendar year of interest (e.g. 2009).

    Returns:
        Cumulative value for the specified entity and year.
    """

    return fetch_cumulative_return_for_entity(entity_id, year)


@_make_tool
def compute_roi_tool(initial_value: float, final_value: float) -> float:
    """Compute the ROI percentage between two monetary values.

    Args:
        initial_value: Starting cumulative value (e.g. 100.0).
        final_value: Ending cumulative value (e.g. 55.0).

    Returns:
        ROI expressed as a percentage where negative values indicate a loss.
    """

    return compute_roi(initial_value, final_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage by rounding and appending the '%' sign.

    Args:
        value: Raw percentage (e.g. -45.0).
        decimals: Number of decimal places to keep (default = 1).

    Returns:
        String representation (e.g. "-45.0%").
    """

    return format_percentage(value, decimals)

# ---------------------------------------------------------------------------
# Supplementary / noise tools – not strictly required to answer the question
# ---------------------------------------------------------------------------


@_make_tool
def list_entities_in_sector_tool(sector: str) -> List[str]:
    """List all company names whose recorded sector matches *sector*.

    Args:
        sector: Sector name such as "Banking" or "Asset Management" (case-insensitive).

    Returns:
        Alphabetically-sorted list of entity names.
    """

    return list_entities_in_sector(sector)


@_make_tool
def fetch_benchmark_id_tool(benchmark_name: str) -> int:
    """Return the internal identifier for a benchmark index.

    Args:
        benchmark_name: Benchmark name (case-insensitive), e.g. "S&P 500 Index".

    Returns:
        Integer primary-key from the ``benchmarks`` table.
    """

    return fetch_benchmark_id(benchmark_name)


@_make_tool
def fetch_cumulative_return_for_benchmark_tool(benchmark_id: int, year: int) -> float:
    """Retrieve the cumulative value (base 100) for a benchmark in a given year.

    Args:
        benchmark_id: Identifier from ``fetch_benchmark_id``.
        year: Calendar year of interest.

    Returns:
        Cumulative return figure for the benchmark/year combination.
    """

    return fetch_cumulative_return_for_benchmark(benchmark_id, year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py                                     #
# ---------------------------------------------------------------------------

TOOLS = [
    fetch_entity_id_tool,
    fetch_cumulative_return_for_entity_tool,
    compute_roi_tool,
    format_percentage_tool,
    # supplementary tools
    list_entities_in_sector_tool,
    fetch_benchmark_id_tool,
    fetch_cumulative_return_for_benchmark_tool,
]
