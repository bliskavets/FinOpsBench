from __future__ import annotations

"""
*smolagents*-compatible proxy that exposes the helper functions from
``tools_augmented.py`` as **callable tools**.  The main script
(``agent_runner.py``) simply imports the list ``TOOLS`` from this module and
hands it to the agent constructor.

IMPORTANT:  The *smolagents* JSON-schema generator is very strict – every
parameter that appears in a tool’s signature **must be documented** in a
Google-style ``Args:`` section of the docstring.  If a parameter description is
missing the library raises ``DocstringParsingException`` at import time.  The
wrappers below therefore provide complete docstrings so that schema generation
works without a hitch.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    get_exchange_rate,
    get_store_count,
    get_total_store_count,
    list_exchange_pairs,
    list_regions_for_store_type,
    list_store_types,
)

###############################################################################
# Core tools – necessary to compute the correct answer                        #
###############################################################################


@_make_tool
def list_store_types_tool(snapshot_date: str = "2014-03-29") -> List[str]:
    """Return every distinct ``store_type`` value recorded for *snapshot_date*.

    Args:
        snapshot_date: The snapshot date in the format ``YYYY-MM-DD``.  Defaults
            to the scenario’s authoritative date ``2014-03-29``.

    Returns:
        Alphabetically-sorted list of store-type strings present in the database
        for the provided *snapshot_date*.
    """

    return list_store_types(snapshot_date)


@_make_tool
def list_regions_for_store_type_tool(
    store_type: str, snapshot_date: str = "2014-03-29"
) -> List[str]:
    """List region names that have data for the specified *store_type* & date.

    Args:
        store_type: Store-type label whose regional availability should be
            queried (e.g. ``"factory"``).
        snapshot_date: Snapshot date in the form ``YYYY-MM-DD``.  Defaults to
            ``2014-03-29``.

    Returns:
        A list of region names (strings) for which a row exists in
        ``store_count`` matching *(store_type, snapshot_date)*.
    """

    return list_regions_for_store_type(store_type, snapshot_date)


@_make_tool
def get_store_count_tool(
    region: str, store_type: str = "factory", snapshot_date: str = "2014-03-29"
) -> int:
    """Return the ``store_count`` for a *(region, store_type, date)* triple.

    Args:
        region: Region name (or substring, case-insensitive) such as
            ``"Americas"``.
        store_type: Type of store whose count is required.  Defaults to
            ``"factory"``.
        snapshot_date: Snapshot date in the form ``YYYY-MM-DD``.  Defaults to
            ``2014-03-29``.

    Returns:
        Integer count of stores for the specified triple.
    """

    return get_store_count(region, store_type, snapshot_date)


@_make_tool
def get_total_store_count_tool(
    store_type: str = "factory", snapshot_date: str = "2014-03-29"
) -> int:
    """Return the *total* store count for the given *store_type* & date.

    Args:
        store_type: Store-type whose grand total is requested. Defaults to
            ``"factory"``.
        snapshot_date: Snapshot date in the form ``YYYY-MM-DD``. Defaults to
            ``2014-03-29``.

    Returns:
        The integer value from the row whose region is exactly ``"total"`` for
        the specified *(store_type, snapshot_date)* slice.
    """

    return get_total_store_count(store_type, snapshot_date)


@_make_tool
def calculate_percentage_tool(part: int, total: int) -> str:
    """Convert *part* / *total* into a rounded, whole-number percentage string.

    Args:
        part: Numerator in the percentage calculation.
        total: Denominator in the percentage calculation.  Must be non-zero.

    Returns:
        Percentage string such as ``"64%"`` representing
        ``round(part / total * 100)``.
    """

    return calculate_percentage(part, total)

###############################################################################
# Distraction / decoy tools – not required for the optimal reasoning path     #
###############################################################################


@_make_tool
def list_exchange_pairs_tool(snapshot_date: str = "2014-03-29") -> List[str]:
    """Return the FX pairs stored for *snapshot_date* (pure distraction).

    Args:
        snapshot_date: Snapshot date in the form ``YYYY-MM-DD``.  Defaults to
            ``2014-03-29``.

    Returns:
        Alphabetically-sorted list of currency-pair strings, e.g. ``["USD/EUR"]``.
    """

    return list_exchange_pairs(snapshot_date)


@_make_tool
def get_exchange_rate_tool(pair: str, snapshot_date: str = "2014-03-29") -> float:
    """Return the FX rate for *pair* on *snapshot_date* (also a distraction).

    Args:
        pair: ISO currency pair in the format ``"USD/JPY"``.
        snapshot_date: Snapshot date in the form ``YYYY-MM-DD``.  Defaults to
            ``2014-03-29``.

    Returns:
        Floating-point exchange rate for the requested pair/date.
    """

    return get_exchange_rate(pair, snapshot_date)

###############################################################################
# Public export – list of *Tool* objects consumed by ``agent_runner.py``      #
###############################################################################

TOOLS = [
    list_store_types_tool,
    list_regions_for_store_type_tool,
    get_store_count_tool,
    get_total_store_count_tool,
    calculate_percentage_tool,
    list_exchange_pairs_tool,  # decoy
    get_exchange_rate_tool,    # decoy
]
