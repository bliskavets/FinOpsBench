from __future__ import annotations

"""tool_proxy.py

This module exposes *smolagents*-compatible wrappers around the public
functions defined in ``tools_augmented.py``.  The wrappers are necessary
because the *smolagents* library expects every callable tool to be
annotated with the ``@tool`` decorator so it can automatically generate
JSON-schemas for argument / return-value validation.

The list ``TOOLS`` exported at the bottom is imported by *agent_runner.py*
and therefore **must** contain every wrapper function that should be
available to the LLM agent.
"""

from typing import Dict, List, Union

# ---------------------------------------------------------------------------
# Import the bare functions that implement the real logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_percentage,
    get_capacity_by_refinery_id,
    get_major_products,
    list_refinery_ids_by_year,
    search_refineries,
    sum_numbers,
)

# ---------------------------------------------------------------------------
# Import the *smolagents* decorator.  Provide a lightweight stub so this file
# can still be imported in environments where *smolagents* is not installed
# (e.g. during static-analysis or unit testing on systems without the pkg).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – the real evaluation env supplies it

    def _make_tool(fn):  # type: ignore
        """Fallback no-op decorator when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# Wrapper functions – one per public tool in *tools_augmented.py*
# The wrappers do NOTHING except forward the call.  Their sole purpose is to
# carry the decorator and a tidy docstring.
# ---------------------------------------------------------------------------


@_make_tool
def search_refineries_tool(keyword: str) -> List[Dict[str, Union[int, str]]]:
    """Search refineries whose *full_location* string contains **keyword**.

    Args:
        keyword: Case-insensitive substring (e.g. "Robinson" or "Illinois").
    Returns:
        A list of dictionaries, each with keys ``refinery_id`` (int) and
        ``full_location`` (str).
    """

    return search_refineries(keyword)


@_make_tool
def list_refinery_ids_by_year_tool(year: int) -> List[int]:
    """Return the IDs of all refineries that have capacity data for *year*.

    Args:
        year: Calendar year of interest, for example ``2008``.
    Returns:
        List of integer ``refinery_id`` values.
    """

    return list_refinery_ids_by_year(year)


@_make_tool
def get_capacity_by_refinery_id_tool(refinery_id: int, year: int) -> int:
    """Get the crude-oil refining capacity (kbpd) for a refinery / year.

    Args:
        refinery_id: Integer ID obtained from the search or listing tools.
        year: Calendar year (e.g. 2008).
    Returns:
        Refining capacity expressed in *thousands of barrels per day* (kbpd).
    """

    return get_capacity_by_refinery_id(refinery_id, year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of the given integers.

    Args:
        numbers: List of ints to be added together.
    Returns:
        Integer sum.
    """

    return sum_numbers(numbers)


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Convert a part/whole ratio into a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must be non-zero).
        precision: Digits after the decimal point (default 1).
    Returns:
        Percentage formatted like ``"20.1%"``.
    """

    return compute_percentage(part, whole, precision)


@_make_tool
def get_major_products_tool(keyword: str) -> List[str]:
    """List distinct products produced by refineries matching *keyword*.

    This is mainly a distractor tool and is *not* required for the core
    capacity-percentage computation.  It is included here for completeness.

    Args:
        keyword: Substring for refinery search (case-insensitive).
    Returns:
        Alphabetically-sorted list of product names.
    """

    return get_major_products(keyword)


# ---------------------------------------------------------------------------
# The master list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    search_refineries_tool,
    list_refinery_ids_by_year_tool,
    get_capacity_by_refinery_id_tool,
    sum_numbers_tool,
    compute_percentage_tool,
    get_major_products_tool,
]
