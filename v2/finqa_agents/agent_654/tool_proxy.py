from __future__ import annotations

"""tool_proxy
~~~~~~~~~~~~~~~
A lightweight proxy that adapts the *raw* business-logic functions exposed in
`tools_augmented.py` so that they can be consumed by HuggingFace's
"smolagents" framework.  Each public function from the domain tool-set is
wrapped with the `@_make_tool` decorator which turns a plain Python callable
into a *smolagents* `Tool` object carrying an auto-generated JSON-schema.

The resulting `TOOLS` list is what `agent_runner.py` imports and feeds to the
`ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import **raw** business-logic helpers from the augmented tool module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_dates_for_channel,
    get_door_count,
    get_total_doors_for_channel,
    compute_percentage,
    get_total_doors_all_channels,  # decoy
    get_latest_wholesale_total,    # decoy
)

###############################################################################
# Mandatory tools (required for the optimal answer path)
###############################################################################


@_make_tool
def list_reporting_dates_for_channel_tool(channel: str) -> List[str]:
    """Return every reporting date that contains data for *channel*.

    Args:
        channel: Distribution channel name (e.g. "wholesale", "retail").

    Returns:
        A list of ISO-formatted strings (YYYY-MM-DD) sorted in ascending
        order representing the dates for which the requested *channel* has
        entries in the warehouse.
    """

    return list_reporting_dates_for_channel(channel)


@_make_tool
def get_door_count_tool(channel: str, geography: str, as_of: str) -> int:
    """Return the door count for a given geography / channel / date.

    Args:
        channel: Distribution channel (e.g. "wholesale").
        geography: Geography label (e.g. "united states and canada").
        as_of: Reporting date in ISO format (YYYY-MM-DD).

    Returns:
        Integer door count for the specified trio of (channel, geography,
        date).  Raises if no matching record exists.
    """

    return get_door_count(channel, geography, as_of)


@_make_tool
def get_total_doors_for_channel_tool(channel: str, as_of: str) -> int:
    """Return the total number of doors for *channel* across all geographies.

    Args:
        channel: Distribution channel (e.g. "wholesale").
        as_of: Reporting date in ISO format.

    Returns:
        Aggregate door count (integer) summed over every geography for the
        requested channel on the given date.
    """

    return get_total_doors_for_channel(channel, as_of)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, round_to_int: bool = True) -> str:
    """Convert a numerator / denominator pair into a percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value; must be non-zero.
        round_to_int: When *True* (default) round to nearest whole percent and
            append "%".  Otherwise return the raw float as a string.

    Returns:
        Percentage formatted as a string – e.g. "42%" when rounding.
    """

    return compute_percentage(numerator, denominator, round_to_int)

###############################################################################
# Supplementary / decoy tools – not necessary for the optimal solution but
# included to mirror the full environment and satisfy agent_runner.py.
###############################################################################


@_make_tool
def get_total_doors_all_channels_tool(as_of: str) -> int:
    """Return total door count across *every* channel and geography.

    Args:
        as_of: Reporting date in ISO format (YYYY-MM-DD).

    Returns:
        Integer representing the grand total doors in the warehouse for the
        provided date.
    """

    return get_total_doors_all_channels(as_of)


@_make_tool
def get_latest_wholesale_total_tool() -> Tuple[str, int]:
    """Return the date and total doors for the most recent wholesale record.

    Returns:
        Tuple ``(date_str, total_doors)`` corresponding to the latest (max
        date) wholesale entry in the dataset.
    """

    return get_latest_wholesale_total()

# ---------------------------------------------------------------------------
# Public export consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_reporting_dates_for_channel_tool,
    get_door_count_tool,
    get_total_doors_for_channel_tool,
    compute_percentage_tool,
    # Decoys – increase search space
    get_total_doors_all_channels_tool,
    get_latest_wholesale_total_tool,
]
