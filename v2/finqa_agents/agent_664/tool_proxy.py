from __future__ import annotations

"""tool_proxy.py
------------------
This file exposes the exact same high-level helper functions that live in
``tools_augmented.py`` as *smolagents* compatible tools.  The
``agent_runner.py`` script will import the **TOOLS** list defined below and
feed it into a ``ToolCallingAgent``.

A small but important implementation detail is that we (re-)create the
augmented SQLite database *at import time* to guarantee that every tool call
succeeds, even when this proxy is imported in a fresh environment.
"""

from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Ensure the synthetic DB exists before any tool is called
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_db

_build_db("synthetic_finance.db")  # idempotent – safe to run multiple times

# ---------------------------------------------------------------------------
# Import the raw helper functions we want to wrap
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    list_all_assumption_names,
    get_option_assumption_value,
    average_numbers,
    list_peer_company_volatilities,
    get_macro_indicator_value,
)

# *smolagents* decorator that turns a regular Python function into a tool
from smolagents.tools import tool as _make_tool

###############################################################################
#                            Tool definitions                                #
###############################################################################

@_make_tool
def list_available_fiscal_years_tool(start_year: Optional[int] = None, end_year: Optional[int] = None) -> List[int]:
    """Return fiscal years that contain option-pricing data.

    Args:
        start_year: If provided, only years **>=** this value are returned.
        end_year:   If provided, only years **<=** this value are returned.

    Returns:
        A list of fiscal years sorted in ascending order.
    """
    return list_available_fiscal_years(start_year, end_year)


@_make_tool
def list_all_assumption_names_tool() -> List[str]:
    """Return every assumption name stored for option-pricing (e.g. ``expected_volatility``).

    Returns:
        A list of assumption names sorted alphabetically.
    """
    return list_all_assumption_names()


@_make_tool
def get_option_assumption_value_tool(fiscal_year: int, assumption_name: str) -> float:
    """Fetch an option-pricing assumption for a specific fiscal year.

    Args:
        fiscal_year: Year of interest (e.g. ``2008``).
        assumption_name: Name of the assumption/metric (e.g. ``"expected_volatility"``).

    Returns:
        The numeric value for the requested assumption.
    """
    return get_option_assumption_value(fiscal_year, assumption_name)


@_make_tool
def average_numbers_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A **non-empty** list of floats.

    Returns:
        The arithmetic mean of the supplied list.
    """
    return average_numbers(numbers)


# ----------------------- Supplementary / noise tools -----------------------

@_make_tool
def list_peer_company_volatilities_tool(fiscal_year: int) -> List[Dict[str, float]]:
    """Return peer-company volatilities (distractor tool).

    Args:
        fiscal_year: Target year.

    Returns:
        List of dicts with keys ``peer`` and ``volatility``.
    """
    return list_peer_company_volatilities(fiscal_year)


@_make_tool
def get_macro_indicator_value_tool(fiscal_year: int, indicator: str) -> float:
    """Retrieve a macro-economic indicator (distractor tool).

    Args:
        fiscal_year: Year of interest.
        indicator: Indicator name (e.g. ``"GDP_GROWTH"``).

    Returns:
        The indicator's numeric value.
    """
    return get_macro_indicator_value(fiscal_year, indicator)


###############################################################################
#                              Public export                                 #
###############################################################################

TOOLS = [
    list_available_fiscal_years_tool,
    list_all_assumption_names_tool,
    get_option_assumption_value_tool,
    average_numbers_tool,
    # noise
    list_peer_company_volatilities_tool,
    get_macro_indicator_value_tool,
]
