from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers from *tools_augmented.py* as JSON-schema-aware tools that
can be consumed by HuggingFace’s *smolagents* runtime.  The only task here is
wrapping every helper with the `@_make_tool` decorator **and** writing
Google-style docstrings that enumerate every parameter under an ``Args:``
section – this is what *smolagents* parses when building the schema.  Nothing
else about the behaviour is changed.
"""

from typing import List, Optional, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_grand_total_maturities,
    list_years_after,
    get_amount_for_year,
    get_amount_for_bucket,
    add_values,
    calculate_percentage,
    # decoys
    get_interest_rate_for_year,
    list_director_equity_grants,
)

###############################################################################
# Core tools – required for the target question
###############################################################################


@_make_tool
def get_grand_total_maturities_tool() -> int:
    """Return the grand-total scheduled debt maturities.

    Args:
        None
    Returns:
        The total of all scheduled debt-maturity amounts across every period
        (denominator when computing a percentage).
    """

    return get_grand_total_maturities()


@_make_tool
def list_years_after_tool(year: int) -> List[int]:
    """List calendar years that have explicit maturity rows strictly **after** *year*.

    Args:
        year: Four-digit reference year (e.g. ``2019``). Any maturity rows with
              a year value strictly greater than this input will be returned.

    Returns:
        A sorted list of calendar years satisfying the criterion.
    """

    return list_years_after(year)


@_make_tool
def get_amount_for_year_tool(year: int) -> Optional[int]:
    """Return the scheduled debt-maturity amount for a single calendar year.

    Args:
        year: Four-digit calendar year whose amount is requested (e.g. ``2018``).

    Returns:
        The maturity amount (in millions) for the given year, or ``None`` if
        the year does not exist in the dataset.
    """

    return get_amount_for_year(year)


@_make_tool
def get_amount_for_bucket_tool(label: str) -> Optional[int]:
    """Return the maturity amount for a non-numeric bucket such as "thereafter".

    Args:
        label: Bucket identifier (case-insensitive), e.g. ``"thereafter"``.

    Returns:
        The maturity amount (in millions) associated with the bucket, or
        ``None`` if the bucket is missing.
    """

    return get_amount_for_bucket(label)


@_make_tool
def add_values_tool(values: List[int]) -> int:
    """Sum a sequence of integers.

    Args:
        values: List of integers to be added together.

    Returns:
        The arithmetic sum of *values*.
    """

    return add_values(values)


@_make_tool
def calculate_percentage_tool(part: int, whole: int) -> str:
    """Convert a fraction to a rounded whole-number percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction. Must be non-zero.

    Returns:
        Percentage string such as ``"69%"``.
    """

    return calculate_percentage(part, whole)

###############################################################################
# Supplemental / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_interest_rate_for_year_tool(year: int) -> Optional[float]:
    """Retrieve the weighted-average interest rate for a given year (decoy).

    Args:
        year: Four-digit calendar year whose interest rate is requested.

    Returns:
        Weighted-average interest rate for the specified year, or ``None`` if
        absent.
    """

    return get_interest_rate_for_year(year)


@_make_tool
def list_director_equity_grants_tool(director_name: str) -> List[Dict[str, Any]]:
    """Return equity-grant records for a named director (noise).

    Args:
        director_name: Exact name of the director (case-sensitive match).

    Returns:
        A list of dictionaries, each containing ``grant_id``, ``shares``,
        ``grant_date`` and ``fair_value`` keys.
    """

    return list_director_equity_grants(director_name)

###############################################################################
# Public list imported by `agent_runner.py`
###############################################################################

TOOLS = [
    # Core tools
    get_grand_total_maturities_tool,
    list_years_after_tool,
    get_amount_for_year_tool,
    get_amount_for_bucket_tool,
    add_values_tool,
    calculate_percentage_tool,
    # Decoys (placed last so the agent can ignore them easily)
    get_interest_rate_for_year_tool,
    list_director_equity_grants_tool,
]
