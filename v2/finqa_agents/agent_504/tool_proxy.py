from __future__ import annotations

"""tool_proxy.py
Expose the finance-domain helper routines in *tools_augmented.py* as
`smolagents`-compatible tools.  The agent_runner.py script imports the
`TOOLS` list defined here and passes it to a `ToolCallingAgent`.

Every wrapper is decorated with `@_make_tool`; **docstrings follow the
Google-style convention** so that *smolagents* can auto-generate the JSON
schemas required for function calling.
"""

from typing import List

# ---------------------------------------------------------------------------
# 3rd-party – smolagents
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain logic – concrete implementations live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    find_acquisitions_by_keyword,
    get_acquisition_id,
    get_metric_for_acquisition,
    calculate_ratio,
    round_to_one_decimal,
    get_market_indicator,
)

###############################################################################
# Wrapper functions (decorated so *smolagents* recognises them as tools)      #
###############################################################################


@_make_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return the names of *all* acquisitions stored in the finance database.

    Returns:
        List[str]: Every acquisition name, ordered by internal ID.
    """

    return list_all_acquisitions()


@_make_tool
def find_acquisitions_by_keyword_tool(keyword: str) -> List[str]:
    """Search acquisition names/descriptions for a keyword (case-insensitive).

    Args:
        keyword (str): Sub-string to look for (e.g. "winkler").

    Returns:
        List[str]: Matching acquisition names (can be an empty list).
    """

    return find_acquisitions_by_keyword(keyword)


@_make_tool
def get_acquisition_id_tool(acquisition_name: str) -> int:
    """Translate a human-readable acquisition name into its numeric ID.

    Args:
        acquisition_name (str): Exact name returned by
            `list_all_acquisitions_tool` (case insensitive).

    Returns:
        int: Primary-key identifier for the acquisition in the database.
    """

    return get_acquisition_id(acquisition_name)


@_make_tool
def get_metric_for_acquisition_tool(acquisition_name: str, metric_name: str) -> float:
    """Fetch a numeric metric for a specific acquisition.

    Args:
        acquisition_name (str): Human-readable name of the acquisition
            (e.g. "Mark Winkler Portfolio").
        metric_name (str): Metric to retrieve (e.g. "total assets acquired").

    Returns:
        float: The requested metric value.
    """

    return get_metric_for_acquisition(acquisition_name, metric_name)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute a percentage without rounding.

    Args:
        numerator (float): Numerator of the ratio.
        denominator (float): Denominator of the ratio (non-zero).

    Returns:
        float: `(numerator / denominator * 100)` with full precision.
    """

    return calculate_ratio(numerator, denominator)


@_make_tool
def round_to_one_decimal_tool(value: float) -> float:
    """Round a number to one decimal place.

    Args:
        value (float): Number to round.

    Returns:
        float: Value rounded to one decimal place.
    """

    return round_to_one_decimal(value)


# ---------------------------------------------------------------------------
# Distraction / supplementary tool — included for completeness               #
# ---------------------------------------------------------------------------


@_make_tool
def get_market_indicator_tool(indicator: str, year: int) -> float:
    """Return the value of a macro-economic indicator for a specific year.

    Note: This tool is *not* required for the main question but is exposed to
    mirror the full toolbox available in ``tools_augmented.py``.

    Args:
        indicator (str): Name of the indicator (e.g. "CPI Inflation").
        year (int): Calendar year (e.g. ``2006``).

    Returns:
        float: Indicator value for the requested year.
    """

    return get_market_indicator(indicator, year)


###############################################################################
# Public registry consumed by agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_all_acquisitions_tool,
    find_acquisitions_by_keyword_tool,
    get_acquisition_id_tool,
    get_metric_for_acquisition_tool,
    calculate_ratio_tool,
    round_to_one_decimal_tool,
    get_market_indicator_tool,  # noise – may tempt the agent
]
