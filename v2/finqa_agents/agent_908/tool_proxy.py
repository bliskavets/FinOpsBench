from __future__ import annotations

"""tool_proxy.py – Exposes the finance-domain helper functions from
`tools_augmented.py` as *smolagents* compatible tools.

The *smolagents.tools.tool* decorator introspects a function’s type hints **and
its docstring** to build a JSON-schema description that the LLM can use when
choosing / populating tool calls.  Therefore **every argument** and the return
value must be documented in the docstring – otherwise an exception will be
raised at import time.

The agent_runner.py script simply performs:

    from tool_proxy import TOOLS

and passes that list into *ToolCallingAgent*.  Consequently, the only public
contract we have to satisfy is the existence of a variable named ``TOOLS``
containing the decorated callables.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions (business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_instrument_id_by_name,
    list_available_dates,
    get_date_id_by_text,
    get_instrument_value_by_ids,
    get_value_for_instrument_on_date,
    calculate_percentage_change,
    compute_average_value_over_period,
)

# ---------------------------------------------------------------------------
# Thin wrappers that add the @tool decorator **and** fully-specified docstrings
# ---------------------------------------------------------------------------


@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return the names of every financial instrument stored in the warehouse.

    Returns:
        List[str]: A lexicographically-sorted list containing the *exact* names
            of all instruments (indices, equities, etc.).
    """

    return list_all_instruments()


@_make_tool
def get_instrument_id_by_name_tool(name: str) -> int:  # noqa: D401
    """Translate an instrument name to its internal numeric identifier.

    Args:
        name (str): The *exact* instrument name – e.g. "amex airline index".

    Returns:
        int: Primary-key identifier from the ``instruments`` table.
    """

    return get_instrument_id_by_name(name)


@_make_tool
def list_available_dates_tool() -> List[str]:
    """Return every distinct date string present in the warehouse.

    Returns:
        List[str]: Date strings in ``MM/DD/YYYY`` format sorted ascending.
    """

    return list_available_dates()


@_make_tool
def get_date_id_by_text_tool(date_text: str) -> int:  # noqa: D401
    """Translate a human-readable date string to its internal identifier.

    Args:
        date_text (str): A date in ``MM/DD/YYYY`` format (e.g. "12/31/2013").

    Returns:
        int: Primary-key identifier from the ``dates`` table.
    """

    return get_date_id_by_text(date_text)


@_make_tool
def get_instrument_value_by_ids_tool(instrument_id: int, date_id: int) -> float:  # noqa: D401
    """Return the numeric value for a given (instrument_id, date_id) pair.

    Args:
        instrument_id (int): Primary-key from the ``instruments`` table.
        date_id (int): Primary-key from the ``dates`` table.

    Returns:
        float: The value recorded in ``instrument_values``.
    """

    return get_instrument_value_by_ids(instrument_id, date_id)


@_make_tool
def get_value_for_instrument_on_date_tool(name: str, date_text: str) -> float:  # noqa: D401
    """Fetch a value directly via *name* and *date* (convenience wrapper).

    Args:
        name (str): Exact instrument name.
        date_text (str): Date in ``MM/DD/YYYY`` format.

    Returns:
        float: Numeric value for that instrument on that date.
    """

    return get_value_for_instrument_on_date(name, date_text)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> int:  # noqa: D401
    """Compute the rounded percent change between two numeric values.

    Args:
        start_value (float): Initial or reference value.
        end_value (float): Final value.

    Returns:
        int: Percentage change rounded to the nearest whole number.
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def compute_average_value_over_period_tool(name: str, date_texts: List[str]) -> float:  # noqa: D401
    """Return the arithmetic mean of an instrument’s values over several dates.

    Args:
        name (str): Exact instrument name.
        date_texts (List[str]): Collection of dates over which to average.

    Returns:
        float: Average value for the instrument across the specified dates.
    """

    return compute_average_value_over_period(name, date_texts)


# ---------------------------------------------------------------------------
# Public registry expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_instruments_tool,
    get_instrument_id_by_name_tool,
    list_available_dates_tool,
    get_date_id_by_text_tool,
    get_instrument_value_by_ids_tool,
    get_value_for_instrument_on_date_tool,
    calculate_percentage_change_tool,
    compute_average_value_over_period_tool,
]
