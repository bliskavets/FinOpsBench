from __future__ import annotations

"""tool_proxy.py

This module exposes a thin proxy layer between *smolagents* and the domain
functions implemented in `tools_augmented.py`.

Every callable that we want the LLM agent to be able to invoke is wrapped with
`@tool` (re-exported here as `_make_tool`).  The decorator converts the Python
function into a `smolagents.Tool` instance whose input / output JSON schema is
inferred automatically from the signature and the doc-string.

The list `TOOLS` is what `agent_runner.py` imports and feeds into the
`ToolCallingAgent` constructor.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_indices,
    search_indices,
    get_index_id,
    get_index_cumulative_value_by_id,
    compute_percentage_change,
    format_as_percentage,
    get_random_market_quote,
)

###############################################################################
# Wrapper functions (decorated) – become `smolagents.Tool` objects
###############################################################################


@_make_tool
def list_all_indices_tool() -> List[str]:
    """Return the names of **all** stock-market indices stored in the database.

    Returns:
        A list of index names sorted alphabetically.
    """

    return list_all_indices()


@_make_tool
def search_indices_tool(keyword: str) -> List[str]:
    """Search for indices whose name contains *keyword*.

    Args:
        keyword: Case-insensitive sub-string to look for inside index names.
    Returns:
        A list with all matching index names (possibly empty).
    """

    return search_indices(keyword)


@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Translate an index *name* to its internal numeric identifier.

    Args:
        index_name: Exact name of the index (e.g. "s&p 500 index").
    Returns:
        Integer `index_id` that other tools accept.
    """

    return get_index_id(index_name)


@_make_tool
def get_index_cumulative_value_by_id_tool(index_id: int, date_iso: str) -> float:
    """Retrieve the cumulative value for (*index_id*, *date_iso*).

    Args:
        index_id: Numeric identifier obtained via `get_index_id_tool`.
        date_iso: Date in ISO format YYYY-MM-DD.
    Returns:
        Floating-point cumulative value for the specified date.
    """

    return get_index_cumulative_value_by_id(index_id, date_iso)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        start_value: Value at the beginning of the period.
        end_value:   Value at the end of the period.
    Returns:
        Percent change expressed as a float (e.g. 8.1 for 8.1%).
    """

    return compute_percentage_change(start_value, end_value)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with a trailing "%".

    Args:
        value:     Numeric value to format (for example 8.094).
        decimals:  Number of decimal places to keep (default = 1).
    Returns:
        A pretty percentage string such as "8.1%".
    """

    return format_as_percentage(value, decimals)


@_make_tool
def get_random_market_quote_tool(index_name: str) -> float:
    """Return a random market quote for *index_name* (distraction tool).

    Args:
        index_name: Name of the index for which the random number is generated.
    Returns:
        Random floating-point number roughly between 80 and 220.
    """

    return get_random_market_quote(index_name)

###############################################################################
# Aggregate the decorated functions into the list that agent_runner expects
###############################################################################

TOOLS = [
    list_all_indices_tool,
    search_indices_tool,
    get_index_id_tool,
    get_index_cumulative_value_by_id_tool,
    compute_percentage_change_tool,
    format_as_percentage_tool,
    get_random_market_quote_tool,  # optional / distraction
]
