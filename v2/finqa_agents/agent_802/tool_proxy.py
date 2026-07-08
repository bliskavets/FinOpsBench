from __future__ import annotations

"""tool_proxy.py
===================
This module adapts the raw helper functions found in *tools_augmented.py* to
HuggingFace’s *smolagents* tool-calling interface.  Each raw function is
wrapped with the `@tool` decorator so that an LLM can invoke it during
execution.

Only a *thin* shim is added – the heavy-lifting logic continues to live in
*tools_augmented.py*.
"""

from typing import List

# ---------------------------------------------------------------------------
# Import the **business-logic** helpers that actually touch the database / math
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies as _search_companies,
    get_net_revenue as _get_net_revenue,
    get_net_income as _get_net_income,
    calc_difference as _calc_difference,
    calc_sum as _calc_sum,
    # Distraction helpers ---------------------------------------------------
    get_ebitda as _get_ebitda,
    list_available_metrics as _list_available_metrics,
)

# ---------------------------------------------------------------------------
# smol-agents decorator used to expose a Python callable as a *tool*
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers – include concise docstrings so that the LLM sees signatures  #
###############################################################################

@_make_tool
def search_companies(keyword: str) -> List[str]:
    """Return every company whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to match against `companies.name`.
    Returns:
        List of matching company names.
    """

    return _search_companies(keyword)


@_make_tool
def get_net_revenue(company_name: str, year: int) -> float:
    """Fetch *net revenue* for the given company & year (millions USD).

    Args:
        company_name: Exact company name as stored in the DB.
        year: Fiscal year (e.g. 2016).
    Returns:
        Net revenue expressed in millions of USD.
    """

    return _get_net_revenue(company_name, year)


@_make_tool
def get_net_income(company_name: str, year: int) -> float:
    """Fetch *net income* for the given company & year (millions USD).

    Args:
        company_name: Exact company name.
        year: Fiscal year.
    Returns:
        Net income in millions of USD.
    """

    return _get_net_income(company_name, year)


@_make_tool
def calc_difference(value_later: float, value_earlier: float) -> float:
    """Return `value_later − value_earlier`.

    Provided as a math helper so that the agent performs arithmetic via a
    tool call that the evaluation harness can inspect.

    Args:
        value_later: Minuend.
        value_earlier: Subtrahend.
    Returns:
        Arithmetic difference.
    """

    return _calc_difference(value_later, value_earlier)


@_make_tool
def calc_sum(a: float, b: float) -> float:
    """Return *a + b*.

    Args:
        a: First addend.
        b: Second addend.
    Returns:
        Sum of the two numbers.
    """

    return _calc_sum(a, b)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################

@_make_tool
def get_ebitda(company_name: str, year: int) -> float:
    """Retrieve EBITDA for the specified company & year (millions USD).

    Args:
        company_name: Company name.
        year: Fiscal year.
    Returns:
        EBITDA in millions of USD.
    """

    return _get_ebitda(company_name, year)


@_make_tool
def list_available_metrics(company_name: str) -> List[str]:
    """List every metric stored for *company_name*.

    Args:
        company_name: Company whose metrics should be enumerated.
    Returns:
        List of metric names (strings).
    """

    return _list_available_metrics(company_name)


# ---------------------------------------------------------------------------
# Aggregate all wrappers into a list that *agent_runner.py* can import.
# ---------------------------------------------------------------------------
TOOLS = [
    search_companies,
    get_net_revenue,
    get_net_income,
    calc_difference,
    calc_sum,
    # Extras / distractions -------------------------------------------------
    get_ebitda,
    list_available_metrics,
]
