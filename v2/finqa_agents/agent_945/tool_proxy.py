from __future__ import annotations

"""tool_proxy.py – wraps the *domain* functions from tools_augmented.py so that
smolagents can call them.  The file is intentionally minimal: it only creates
@_make_tool-decorated thin wrappers around the real logic and then exposes them
via the TOOLS list, which agent_runner.py relies upon.
"""

from typing import List, Tuple, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *actual* business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_recent_years,
    get_quarterly_catastrophe_losses,
    get_annual_catastrophe_loss_summary,
    get_market_index_level,      # distractor
    list_reinsurance_contracts,  # distractor
)

###############################################################################
# Wrapper helpers – one light function per underlying tool                    #
###############################################################################

@_make_tool
def get_recent_years_tool(n: int) -> List[int]:
    """Return the *n* most-recent calendar years that have catastrophe-loss data.

    Args:
        n: Number of most-recent years to retrieve (e.g. 3).
    Returns:
        A list of years in descending order (most recent first).
    """
    return get_recent_years(n)


@_make_tool
def get_quarterly_catastrophe_losses_tool(year: int) -> List[Tuple[int, float]]:
    """Return quarterly catastrophe losses for the specified year.

    Args:
        year: Calendar year (e.g. 2017).
    Returns:
        A list of tuples ``(quarter, loss_million)`` ordered by *quarter*.
    """
    return get_quarterly_catastrophe_losses(year)


@_make_tool
def get_annual_catastrophe_loss_summary_tool(year: int) -> Optional[float]:
    """Return the *annual* catastrophe-loss summary for ``year`` (if any).

    Args:
        year: Calendar year.
    Returns:
        The pre-tax catastrophe loss in millions of USD, or ``None``.
    """
    return get_annual_catastrophe_loss_summary(year)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools – not required for the optimal reasoning   #
# path but exposed to replicate the full environment.                         #
# ---------------------------------------------------------------------------

@_make_tool
def get_market_index_level_tool(as_of_date: str, index_name: str) -> Optional[float]:
    """Return the level of a market index on a given date.

    Args:
        as_of_date: Date string in YYYY-MM-DD format.
        index_name: Name of the index (e.g., "S&P 500").
    Returns:
        Index level as a float, or ``None`` if data not present.
    """
    return get_market_index_level(as_of_date, index_name)


@_make_tool
def list_reinsurance_contracts_tool(year: int) -> List[Tuple[str, str, float]]:
    """List reinsurance contracts in force for a given year.

    Args:
        year: Calendar year.
    Returns:
        A list of tuples ``(contract_name, coverage, limit_million)``.
    """
    return list_reinsurance_contracts(year)

###############################################################################
# The list consumed by agent_runner.py                                        #
###############################################################################

TOOLS = [
    get_recent_years_tool,
    get_quarterly_catastrophe_losses_tool,
    get_annual_catastrophe_loss_summary_tool,
    get_market_index_level_tool,      # distractor
    list_reinsurance_contracts_tool,  # distractor
]
