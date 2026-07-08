from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *exact* same set of callable tools that exist in ``tools_augmented.py``
wrapped with the ``@tool`` decorator supplied by *smolagents* so that
`agent_runner.py` can import a list named ``TOOLS``.

Only thin wrappers are added – they simply forward the call to the real helper
functions but enrich them with docstrings so that *smolagents* can auto-generate
JSON schemas for tool invocation.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers (these hit the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_years_for_company,
    get_cumulative_value_for_company,
    find_benchmark_id,
    list_years_for_benchmark,
    get_cumulative_value_for_benchmark,
)

# ---------------------------------------------------------------------------
# Public tools exposed to the LLM agent
# ---------------------------------------------------------------------------

@_make_tool
def find_company_id_tool(company_name: str) -> int:  # noqa: D401 – tool stub
    """Resolve a textual company name to its internal numeric identifier.

    Args:
        company_name: Case-insensitive company name, e.g. ``"jpmorgan chase"``.

    Returns:
        Integer primary-key id of the company inside the database.
    """
    return find_company_id(company_name)


@_make_tool
def list_years_for_company_tool(company_id: int) -> List[int]:
    """List calendar years for which cumulative-return data exist for a company.

    Args:
        company_id: Numeric id obtained via ``find_company_id_tool``.

    Returns:
        Sorted list of available years (e.g. ``[2013, 2014, 2015]``).
    """
    return list_years_for_company(company_id)


@_make_tool
def get_cumulative_value_for_company_tool(company_id: int, year: int) -> float:
    """Fetch the cumulative total-return value for a company in a specific year.

    Args:
        company_id: Numeric id of the company.
        year: Four-digit calendar year, e.g. ``2018``.

    Returns:
        Cumulative dollar value (base=100) reported for that company & year.
    """
    return get_cumulative_value_for_company(company_id, year)


# ------------------------------ Benchmark tools --------------------------- #

@_make_tool
def find_benchmark_id_tool(benchmark_name: str) -> int:
    """Resolve a benchmark name to its internal numeric identifier.

    Args:
        benchmark_name: Textual benchmark name, e.g. ``"s&p 500 index"``.

    Returns:
        Integer id of the benchmark inside the database.
    """
    return find_benchmark_id(benchmark_name)


@_make_tool
def list_years_for_benchmark_tool(benchmark_id: int) -> List[int]:
    """List calendar years available for a given benchmark.

    Args:
        benchmark_id: Numeric id from ``find_benchmark_id_tool``.

    Returns:
        Sorted list of four-digit years.
    """
    return list_years_for_benchmark(benchmark_id)


@_make_tool
def get_cumulative_value_for_benchmark_tool(benchmark_id: int, year: int) -> float:
    """Retrieve a benchmark's cumulative value for a given year.

    Args:
        benchmark_id: Numeric id of the benchmark.
        year: Four-digit calendar year.

    Returns:
        Cumulative total-return dollar value for the benchmark in that year.
    """
    return get_cumulative_value_for_benchmark(benchmark_id, year)

# ---------------------------------------------------------------------------
# List of tools consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    find_company_id_tool,
    list_years_for_company_tool,
    get_cumulative_value_for_company_tool,
    find_benchmark_id_tool,
    list_years_for_benchmark_tool,
    get_cumulative_value_for_benchmark_tool,
]
