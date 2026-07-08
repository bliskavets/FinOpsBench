from __future__ import annotations

"""Proxy module that exposes the business-logic helpers found in
``tools_augmented.py`` as *smolagents* tools.

The agent_runner.py script expects a symbol named ``TOOLS`` that is a list of
callables **already decorated** with ``@smolagents.tools.tool`` so that the
LLM can invoke them during reasoning.  We therefore wrap each public helper
from *tools_augmented* with a thin passthrough that simply forwards the call.

The doc-strings MUST list the arguments explicitly so that *smolagents* can
infer the JSON schema for each tool – omitting them would raise a run-time
error when the agent starts.
"""

from typing import Dict, List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Underlying domain functions (business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_benchmarks,
    get_index_metadata,
    list_available_dates,
    get_index_value_on_date,
    get_first_and_last_values_between,
    calculate_percentage_change,
    get_daily_closing_price,
    list_tickers_with_price_data,
)

# ---------------------------------------------------------------------------
#  Thin wrappers that make the above callables usable by *smolagents*
# ---------------------------------------------------------------------------


@_make_tool
def list_all_benchmarks_tool() -> List[str]:
    """Return the names of **all** benchmarks / indices in the database."""

    return list_all_benchmarks()


@_make_tool
def get_index_metadata_tool(index_name: str) -> Dict[str, Optional[str]]:  # type: ignore[type-arg]
    """Retrieve meta-data for the specified benchmark.

    Args:
        index_name: Name of the benchmark / index (case-insensitive).

    Returns:
        A dictionary containing keys such as ``category`` and ``region``.
    """

    return get_index_metadata(index_name)


@_make_tool
def list_available_dates_tool(index_name: str) -> List[str]:
    """List every observation date for which data exists for the benchmark.

    Args:
        index_name: Benchmark / index name (case-insensitive).

    Returns:
        Sorted list of ISO date strings (YYYY-MM-DD).
    """

    return list_available_dates(index_name)


@_make_tool
def get_index_value_on_date_tool(index_name: str, date: str) -> float:
    """Return the cumulative $100-basis value for *index_name* on *date*.

    Args:
        index_name: Benchmark / index name.
        date:       Observation date ("YYYY-MM-DD" or "M/D/YYYY").

    Returns:
        Float representing what $100 invested at inception is worth on the
        specified date (e.g. ``127.0``).
    """

    return get_index_value_on_date(index_name, date)


@_make_tool
def get_first_and_last_values_between_tool(index_name: str, start_date: str, end_date: str) -> Tuple[float, float]:
    """Fetch earliest value ≥ *start_date* and latest value ≤ *end_date*.

    Args:
        index_name: Benchmark / index name.
        start_date: Interval start (inclusive) – either format accepted.
        end_date:   Interval end   (inclusive).

    Returns:
        Tuple ``(first_value, last_value)``.
    """

    return get_first_and_last_values_between(index_name, start_date, end_date)


@_make_tool
def calculate_percentage_change_tool(initial_value: float, final_value: float) -> float:
    """Compute percentage change between two values.

    Args:
        initial_value: Value at the beginning of the period.
        final_value:   Value at the end of the period.

    Returns:
        Percentage change calculated as ``(final − initial)/initial × 100``.
    """

    return calculate_percentage_change(initial_value, final_value)


# ---------------------------------------------------------------------------
#  Decoy / noise tools – not required for the optimal answer, but exported
#  so that the environment mirrors the full production toolset.
# ---------------------------------------------------------------------------


@_make_tool
def get_daily_closing_price_tool(ticker: str, date: str) -> float:
    """Return daily closing price for *ticker* on *date* (decoy dataset).

    Args:
        ticker: Stock ticker symbol (e.g. "AAPL").
        date:   Trading date ("YYYY-MM-DD" or "M/D/YYYY").
    """

    return get_daily_closing_price(ticker, date)


@_make_tool
def list_tickers_with_price_data_tool() -> List[str]:
    """List equity tickers for which dummy daily-price data exists (decoy)."""

    return list_tickers_with_price_data()


# ---------------------------------------------------------------------------
#  The list that agent_runner.py imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_benchmarks_tool,
    get_index_metadata_tool,
    list_available_dates_tool,
    get_index_value_on_date_tool,
    get_first_and_last_values_between_tool,
    calculate_percentage_change_tool,
    get_daily_closing_price_tool,   # decoy
    list_tickers_with_price_data_tool,  # decoy
]
