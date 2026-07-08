"""tool_proxy.py

Expose the augmented finance-domain helper functions as *smolagents* tools so
that an external agent (see `agent_runner.py`) can invoke them via the
function-calling interface.

Every wrapper merely forwards its arguments to the underlying implementation
in `tools_augmented.py`; no additional logic is introduced.  The only extra
step we perform is to (re)create the SQLite database at *import* time so that
all tables expected by `tools_augmented` are guaranteed to exist.  The database
builder is *idempotent* – calling it repeatedly is safe.
"""
from __future__ import annotations

import os
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists *before* importing any tool helpers.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_db  # noqa: E402

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")
create_db(_DB_PATH)  # Safe to call multiple times – always yields fresh DB

# ---------------------------------------------------------------------------
# Import the real business-logic helpers *after* the DB is ready.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_indices,
    list_price_types,
    get_index_id,
    get_price_type_id,
    get_price,
    get_raw_price,
    get_total_return_price,
    calculate_return,
    format_percentage,
    get_macro_events,
)

# Decorator that converts a plain callable → `Tool` object understood by
# *smolagents*.
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
# 1. Discovery helpers
###############################################################################

@_make_tool
def list_indices_tool() -> List[str]:
    """Return the names of *all* indices stored in the synthetic database.

    Args:
        None
    Returns:
        A list of index names sorted alphabetically.
    """
    return list_indices()


@_make_tool
def list_price_types_tool() -> List[str]:
    """Return every available price-series type.

    Args:
        None
    Returns:
        A list containing strings such as ``"raw"``, ``"rebased"``, …
    """
    return list_price_types()

###############################################################################
# 2. ID-translation helpers
###############################################################################

@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Translate an *index name* to its internal numeric identifier.

    Args:
        index_name: Human-readable name of the index (case-insensitive),
            e.g. ``"s&p 500 index"``.

    Returns:
        The integer primary-key that represents the requested index inside the
        database.
    """
    return get_index_id(index_name)


@_make_tool
def get_price_type_id_tool(type_name: str) -> int:
    """Translate a price-series type to its numeric identifier.

    Args:
        type_name: Name of the price type – for example ``"raw"`` or
            ``"rebased"``.

    Returns:
        Integer id for the given price-series type.
    """
    return get_price_type_id(type_name)

###############################################################################
# 3. Data-access helpers
###############################################################################

@_make_tool
def get_price_tool(index_id: int, price_type_id: int, date: str) -> float:
    """Fetch the price for a given combination of identifiers on *date*.

    Args:
        index_id: Numeric id obtained via :pyfunc:`get_index_id_tool`.
        price_type_id: Numeric id obtained via :pyfunc:`get_price_type_id_tool`.
        date: Date string in either ``MM/DD/YY`` (e.g. ``"12/31/04"``) or ISO
            ``YYYY-MM-DD`` format.

    Returns:
        The price as a floating-point number.
    """
    return get_price(index_id, price_type_id, date)


@_make_tool
def get_raw_price_tool(index_name: str, date: str) -> float:
    """Fetch a *raw* price directly using the index name.

    Args:
        index_name: Human-readable index name.
        date: Date string (``MM/DD/YY`` or ``YYYY-MM-DD``).

    Returns:
        Raw price value for the specified index/date.
    """
    return get_raw_price(index_name, date)


@_make_tool
def get_total_return_price_tool(index_name: str, date: str) -> float:
    """Fetch a *total-return* price directly using the index name.

    Args:
        index_name: Human-readable index name.
        date: Date string (``MM/DD/YY`` or ``YYYY-MM-DD``).

    Returns:
        Total-return price value for the specified index/date.
    """
    return get_total_return_price(index_name, date)

###############################################################################
# 4. Finance-math helpers
###############################################################################

@_make_tool
def calculate_return_tool(initial_price: float, final_price: float) -> float:
    """Compute the percentage gain/loss between two price points.

    Args:
        initial_price: Price at the purchase date.
        final_price: Price at the sale date.

    Returns:
        ROI expressed as a percentage – positive for gains, negative for losses.
    """
    return calculate_return(initial_price, final_price)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Pretty-print a numeric percentage value.

    Args:
        value: Numeric percentage (e.g. ``21.487``).
        decimals: Number of decimal places to round to.  Defaults to ``1``.

    Returns:
        Formatted percentage string such as ``"21.5%"``.
    """
    return format_percentage(value, decimals)

###############################################################################
# 5. Miscellaneous helper (mostly distraction)
###############################################################################

@_make_tool
def get_macro_events_tool(start_date: str, end_date: str) -> List[Tuple[str, str]]:
    """Return macro-economic events between *start_date* and *end_date*.

    Args:
        start_date: Start of the interval (``MM/DD/YY`` or ``YYYY-MM-DD``).
        end_date: End of the interval.

    Returns:
        A list of ``(event_date, description)`` tuples ordered by date.
    """
    return get_macro_events(start_date, end_date)

###############################################################################
# 6. Registry consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_indices_tool,
    list_price_types_tool,
    get_index_id_tool,
    get_price_type_id_tool,
    get_price_tool,
    get_raw_price_tool,
    get_total_return_price_tool,
    calculate_return_tool,
    format_percentage_tool,
    get_macro_events_tool,
]
