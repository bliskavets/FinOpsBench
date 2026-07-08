"""tool_proxy.py – bridges *tools_augmented.py* with the HuggingFace *smolagents*
framework used in agent_runner.py.

For every public helper in tools_augmented.py we create a thin wrapper that
is decorated with `@_make_tool` so that the LLM can call it via the
function-calling interface.

The exported list `TOOLS` aggregates every wrapper and is what
agent_runner.py imports.
"""
from __future__ import annotations

from typing import List, Dict

# ---------------------------------------------------------------------------
# Import the *domain* helpers that perform the real work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_symbols,
    list_series_letters,
    get_symbols_for_series_letter,
    list_metric_types,
    get_company_id,
    get_metric_value,
    get_metric_value_by_company,
    list_year_end_dates,
    calculate_percentage_change,
    get_dividend_yield,
    get_all_metrics_for_symbol_on_date,
)

# The decorator that turns a normal function into a *smolagents* Tool
from smolagents.tools import tool as _make_tool

###############################################################################
# Public wrappers – one per helper in tools_augmented.py
###############################################################################

@_make_tool
def list_all_symbols_tool() -> List[str]:
    """Return every ticker symbol present in the finance database.

    Args:
        None
    Returns:
        List[str]: Alphabetically-sorted ticker symbols.
    """
    return list_all_symbols()


@_make_tool
def list_series_letters_tool() -> List[str]:
    """List the distinct share-class letters (e.g., "A", "B", "C").

    Args:
        None
    Returns:
        List[str]: Available share-class letters.
    """
    return list_series_letters()


@_make_tool
def get_symbols_for_series_letter_tool(letter: str) -> List[str]:
    """Return ticker symbol(s) that correspond to a share-class *letter*.

    Args:
        letter (str): Share-class letter, case-insensitive.
    Returns:
        List[str]: Matching ticker symbols.
    """
    return get_symbols_for_series_letter(letter)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return the names of numeric *metric_type*s stored in the DB.

    Args:
        None
    Returns:
        List[str]: Metric type strings such as "TOTAL_RETURN".
    """
    return list_metric_types()


@_make_tool
def get_company_id_tool(symbol: str) -> int:
    """Resolve a ticker *symbol* to its internal company_id.

    Args:
        symbol (str): Ticker symbol (e.g., "DISCB").
    Returns:
        int: Primary-key of the company row.
    """
    return get_company_id(symbol)


@_make_tool
def get_metric_value_tool(symbol: str, metric_type: str, date: str) -> float:
    """Fetch a metric value for (*symbol*, *metric_type*, *date*).

    Args:
        symbol (str): Ticker symbol.
        metric_type (str): Metric name such as "TOTAL_RETURN".
        date (str): ISO date string "YYYY-MM-DD".
    Returns:
        float: Requested value.
    """
    return get_metric_value(symbol, metric_type, date)


@_make_tool
def get_metric_value_by_company_tool(company_id: int, metric_type: str, date: str) -> float:
    """Fetch a metric value by *company_id* instead of *symbol*.

    Args:
        company_id (int): Internal PK from *companies* table.
        metric_type (str): Metric type name.
        date (str): ISO date string.
    Returns:
        float: Requested value.
    """
    return get_metric_value_by_company(company_id, metric_type, date)


@_make_tool
def list_year_end_dates_tool(year: int) -> List[str]:
    """Return dates flagged as year-end for the given calendar *year*.

    Args:
        year (int): Calendar year, e.g., 2017.
    Returns:
        List[str]: Year-end dates (normally one, like "2017-12-31").
    """
    return list_year_end_dates(year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 2) -> float:
    """Compute percentage change from *start_value* to *end_value*.

    Args:
        start_value (float): Starting value.
        end_value   (float): Ending value.
        precision   (int, optional): Decimal precision (default 2).
    Returns:
        float: Percentage change rounded to *precision* decimals.
    """
    return calculate_percentage_change(start_value, end_value, precision)


@_make_tool
def get_dividend_yield_tool(symbol: str, date: str) -> float:
    """Return the DIVIDEND_YIELD metric – mostly a distraction tool.

    Args:
        symbol (str): Ticker symbol.
        date (str): ISO date string.
    Returns:
        float: Dividend yield percentage.
    """
    return get_dividend_yield(symbol, date)


@_make_tool
def get_all_metrics_for_symbol_on_date_tool(symbol: str, date: str) -> Dict[str, float]:
    """Return **all** metrics recorded for *symbol* on *date*.

    Args:
        symbol (str): Ticker symbol.
        date (str): ISO date string.
    Returns:
        Dict[str, float]: Mapping metric_type → value.
    """
    return get_all_metrics_for_symbol_on_date(symbol, date)


###############################################################################
# Aggregate – this is what agent_runner.py imports
###############################################################################

TOOLS = [
    list_all_symbols_tool,
    list_series_letters_tool,
    get_symbols_for_series_letter_tool,
    list_metric_types_tool,
    get_company_id_tool,
    get_metric_value_tool,
    get_metric_value_by_company_tool,
    list_year_end_dates_tool,
    calculate_percentage_change_tool,
    get_dividend_yield_tool,
    get_all_metrics_for_symbol_on_date_tool,
]
