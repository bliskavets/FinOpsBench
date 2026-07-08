from __future__ import annotations

"""tool_proxy.py

This module exposes the same domain-specific helpers that exist in
`tools_augmented.py`, but wraps every callable with the `@_make_tool`
decorator so that a *smolagents* `ToolCallingAgent` can invoke them.  The
wrappers add the strict type-hints & docstrings that **smolagents** requires
while delegating the real work to the underlying implementation.

The list of wrapped tool objects is exported as `TOOLS` and imported by
`agent_runner.py`.
"""

from typing import List

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists before any of the tools touch it.
# ---------------------------------------------------------------------------
try:
    from synthetic_db_generator_augmented import build_database  # type: ignore

    # The generator is idempotent; running it on every import keeps things
    # simple and guarantees the augmented schema is present.
    build_database("synthetic_finance.db")
except Exception as exc:  # pragma: no cover – defensive; should not fire
    print(f"[tool_proxy] Warning: could not (re)build synthetic DB: {exc}")

# ---------------------------------------------------------------------------
# Import the *actual* business-logic helpers that live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_benchmarks,
    list_available_currencies,
    list_benchmark_currencies,
    get_price_in_currency,
    convert_currency,
    compute_percentage_change,
    get_latest_price,
)

# smolagents decorator used to register a function as a callable Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper functions – each one simply forwards to the real helper but adds the
# signature / description that smolagents needs for automatic tool-calling.
###############################################################################


@_make_tool
def list_available_benchmarks_tool() -> List[str]:
    """Return the names of all commodity / energy benchmarks stored in the DB."""

    return list_available_benchmarks()


@_make_tool
def list_available_currencies_tool() -> List[str]:
    """Return ISO currency codes for which price data exist in the DB."""

    return list_available_currencies()


@_make_tool
def list_benchmark_currencies_tool(benchmark_name: str) -> List[str]:
    """List currencies in which *benchmark_name* has price records.

    Args:
        benchmark_name: Benchmark name (e.g., "WTI Crude Oil").
    Returns:
        Alphabetically-sorted ISO codes such as ["EUR", "USD"].
    """

    return list_benchmark_currencies(benchmark_name)


@_make_tool
def get_price_in_currency_tool(benchmark_name: str, year: int, currency_code: str) -> float:
    """Return stored price for a given (benchmark, year, currency) triple.

    Args:
        benchmark_name: Name of the benchmark – e.g., "WTI Crude Oil".
        year: Calendar year – e.g., 2009.
        currency_code: ISO code such as "USD".
    Returns:
        Numeric price as a float.
    """

    return get_price_in_currency(benchmark_name, year, currency_code)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str) -> float:
    """Convert *amount* from *from_currency* into *to_currency* using stored FX spot rates.

    Args:
        amount: Numeric amount expressed in *from_currency* units.
        from_currency: ISO code of the source currency (e.g., "EUR").
        to_currency: ISO code of the destination currency (e.g., "USD").
    Returns:
        Converted monetary amount in *to_currency* units.
    """

    return convert_currency(amount, from_currency, to_currency)


@_make_tool
def compute_percentage_change_tool(old_price: float, new_price: float, decimals: int = 1) -> float:
    """Compute percent change between two prices and round to *decimals* places.

    Args:
        old_price: Starting value.
        new_price: Ending value.
        decimals: Number of decimal places to round to (default 1).
    Returns:
        Percent change as a float.
    """

    return compute_percentage_change(old_price, new_price, decimals)


@_make_tool
def get_latest_price_tool(benchmark_name: str, currency_code: str = "USD") -> float:
    """Return the most recent yearly price available for *benchmark_name*.

    Args:
        benchmark_name: Name of benchmark – e.g., "AECO Natural Gas Sales Index".
        currency_code: ISO currency code; defaults to "USD".
    Returns:
        Latest recorded price as float.
    """

    return get_latest_price(benchmark_name, currency_code)


# ---------------------------------------------------------------------------
# Aggregate the tool objects in the exact order expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_benchmarks_tool,
    list_available_currencies_tool,
    list_benchmark_currencies_tool,
    get_price_in_currency_tool,
    convert_currency_tool,
    compute_percentage_change_tool,
    get_latest_price_tool,
]
