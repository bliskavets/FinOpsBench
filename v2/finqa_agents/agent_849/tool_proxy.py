from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
The *agent_runner.py* script expects to `import TOOLS` from this module and
hand that list to *smolagents*’ ``ToolCallingAgent``.

The underlying business logic already exists in ``tools_augmented.py`` – we
simply wrap each low-level helper with the ``@tool`` decorator provided by
smolagents so that the agent can invoke them via the function-calling
interface of modern chat models (e.g. OpenAI’s JSON tools).
"""

from typing import List, Dict

# ---------------------------------------------------------------------------
# Third-party helper – the decorator that turns a Python function into a
# smolagents *Tool* object.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the synthetic environment’s toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_tickers as _list_all_tickers,
    get_stock_full_name as _get_stock_full_name,
    list_years_available as _list_years_available,
    get_yearly_total_return_factor as _get_yearly_total_return_factor,
    get_yearly_total_return_factors as _get_yearly_total_return_factors,
    multiply_factors as _multiply_factors,
    sample_daily_prices as _sample_daily_prices,
    average_daily_price as _average_daily_price,
)

###############################################################################
# 1)  *Essential* tools – required to solve the performance-comparison task   #
###############################################################################

@_make_tool
def list_all_tickers_tool() -> List[str]:
    """Return **all** ticker symbols present in the synthetic database.

    Returns:
        A list of ticker strings, e.g. ``["AAPL", "DISCB", "SP500"]``.
    """

    return _list_all_tickers()


@_make_tool
def get_stock_full_name_tool(ticker: str) -> str:
    """Return the descriptive company / index name for *ticker*.

    Args:
        ticker: Security or index symbol (case-insensitive).

    Returns:
        Full human-readable name associated with the ticker.
    """

    return _get_stock_full_name(ticker)


@_make_tool
def list_years_available_tool(ticker: str) -> List[int]:
    """List calendar years for which *yearly* total-return factors exist.

    Args:
        ticker: Symbol whose data coverage you wish to inspect.

    Returns:
        Sorted list of 4-digit years.
    """

    return _list_years_available(ticker)


@_make_tool
def get_yearly_total_return_factor_tool(ticker: str, year: int) -> float:
    """Fetch the total-return factor (1 + r) for one *(ticker, year)* pair.

    Args:
        ticker: Symbol to query.
        year:   Four-digit calendar year (e.g. 2016).

    Returns:
        Total-return factor as a float.
    """

    return _get_yearly_total_return_factor(ticker, year)


@_make_tool
def get_yearly_total_return_factors_tool(ticker: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping of yearly total-return factors for an inclusive range.

    Args:
        ticker:      Ticker symbol.
        start_year:  First year in the range (inclusive).
        end_year:    Last year in the range (inclusive).

    Returns:
        ``{year: factor}`` dictionary for every year in the interval.
    """

    return _get_yearly_total_return_factors(ticker, start_year, end_year)


@_make_tool
def multiply_factors_tool(factors: List[float]) -> float:
    """Multiply numeric *factors* together and return the product.

    Args:
        factors: Sequence of floats (e.g. ``[0.95, 1.12, 1.03]``).

    Returns:
        Cumulative product of the supplied numbers.
    """

    return _multiply_factors(factors)

###############################################################################
# 2)  *Supplementary* / distraction tools – not strictly necessary           #
###############################################################################

@_make_tool
def sample_daily_prices_tool(ticker: str, year: int, n: int = 5) -> List[float]:
    """Return up to *n* randomly chosen adjusted-close prices for *ticker*/*year*.

    Args:
        ticker: Symbol to query.
        year:   4-digit calendar year.
        n:      Maximum number of prices to return (default 5).

    Returns:
        List of floats representing prices.
    """

    return _sample_daily_prices(ticker, year, n)


@_make_tool
def average_daily_price_tool(ticker: str, year: int) -> float:
    """Compute the arithmetic mean adjusted-close price for one year.

    Args:
        ticker: Symbol to query.
        year:   4-digit year.

    Returns:
        Mean adjusted-close price as a float.
    """

    return _average_daily_price(ticker, year)

###############################################################################
# 3)  Export list of *Tool* objects                                          #
###############################################################################

TOOLS: List["Tool"] = [  # type: ignore[name-defined] – Tool provided by smolagents
    list_all_tickers_tool,
    get_stock_full_name_tool,
    list_years_available_tool,
    get_yearly_total_return_factor_tool,
    get_yearly_total_return_factors_tool,
    multiply_factors_tool,
    # Distraction helpers
    sample_daily_prices_tool,
    average_daily_price_tool,
]