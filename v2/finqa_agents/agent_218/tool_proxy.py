from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
*smolagents* Tool objects so that they can be consumed by
*agent_runner.py*.

The business logic remains in *tools_augmented.py* – here we simply wrap
those callables with the `@_make_tool` decorator so that *smolagents*
can discover their signatures and JSON-schema definitions.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # smolagents decorator

from tools_augmented import (
    get_benchmark_id_by_name,
    get_price_cents,
    convert_cents_to_dollars,
    calculate_percentage_change,
    list_benchmarks_by_category,
    get_regional_demand_index,
)

# ---------------------------------------------------------------------------
# Core tools – required for the benchmark-price percentage-change task
# ---------------------------------------------------------------------------


@_make_tool
def get_benchmark_id_by_name_tool(benchmark_name: str) -> int:
    """Return the internal database ID for **benchmark_name**.

    Args:
        benchmark_name: Exact benchmark name (e.g. "wti crude oil").

    Returns:
        Integer identifier used in the SQLite schema for the specified
        benchmark.
    """

    return get_benchmark_id_by_name(benchmark_name)


@_make_tool
def get_price_cents_tool(benchmark_id: int, year: int) -> int:
    """Fetch the average yearly price for *benchmark_id* in **cents**.

    Args:
        benchmark_id: ID obtained via ``get_benchmark_id_by_name_tool``.
        year: Calendar year for which the price is requested (e.g. 2012).

    Returns:
        Average yearly price expressed in U.S. cents.
    """

    return get_price_cents(benchmark_id, year)


@_make_tool
def convert_cents_to_dollars_tool(price_cents: int) -> float:
    """Convert an amount expressed in **cents** to U.S. **dollars**.

    Args:
        price_cents: Price in cents (e.g. 9_415).

    Returns:
        Price expressed in dollars (e.g. 94.15).
    """

    return convert_cents_to_dollars(price_cents)


@_make_tool
def calculate_percentage_change_tool(start_price: float, end_price: float) -> float:
    """Compute the percentage change from *start_price* to *end_price*.

    Args:
        start_price: Starting value in dollars.
        end_price:   Ending value in dollars.

    Returns:
        Percentage change; positive for increases, negative for decreases.
    """

    return calculate_percentage_change(start_price, end_price)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – exposed for completeness
# ---------------------------------------------------------------------------


@_make_tool
def list_benchmarks_by_category_tool(category: str) -> List[str]:
    """List all benchmark names that belong to **category**.

    Args:
        category: Commodity category such as "crude" or "gas".

    Returns:
        A list of benchmark names that fall under the specified category.
    """

    return list_benchmarks_by_category(category)


@_make_tool
def get_regional_demand_index_tool(region: str, year: int) -> float:
    """Return the synthetic demand index for *region* and *year*.

    Args:
        region: Region code (e.g. "EMEA", "APAC").
        year:   Calendar year of interest.

    Returns:
        Synthetic demand-index value (unitless).
    """

    return get_regional_demand_index(region, year)


# ---------------------------------------------------------------------------
# Aggregate the callable objects into the list expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_benchmark_id_by_name_tool,
    get_price_cents_tool,
    convert_cents_to_dollars_tool,
    calculate_percentage_change_tool,
    list_benchmarks_by_category_tool,
    get_regional_demand_index_tool,
]
