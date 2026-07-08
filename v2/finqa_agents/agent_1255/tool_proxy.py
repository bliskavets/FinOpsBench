from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module wraps the helper functions implemented in **tools_augmented.py**
with the `@_make_tool` decorator from *smolagents* so that a
`ToolCallingAgent` can invoke them.  Each wrapper’s docstring follows the
Google-style convention expected by *smolagents*: every parameter is listed
under an ``Args:`` section and a ``Returns:`` section is provided.  The module
exports a list called ``TOOLS`` that is imported by *agent_runner.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (defined elsewhere and already tested)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_known_asset_aliases,
    canonical_asset_name,
    asset_id_from_name,
    year_end_period_id,
    fetch_reported_amount,
    compute_difference,
    format_financial_delta,
    quarterly_average_amount,  # ← distractor but still exposed
)

###############################################################################
# Thin wrapper functions exposed as *tools*                                   #
###############################################################################


@_make_tool
def list_all_known_asset_aliases_tool() -> List[str]:
    """Return every alias stored for any asset name.

    Returns:
        List[str]: A sorted list of all known aliases.
    """

    return list_all_known_asset_aliases()


@_make_tool
def canonical_asset_name_tool(alias_or_name: str) -> str:
    """Resolve an alias (or canonical name) to the *canonical* asset name.

    Args:
        alias_or_name (str): Either an alias such as "AFS" or the canonical
            name itself (e.g., "available-for-sale securities").

    Returns:
        str: The canonical asset name corresponding to the input.
    """

    return canonical_asset_name(alias_or_name)


@_make_tool
def asset_id_from_name_tool(canonical_name: str) -> int:
    """Return the internal ``asset_id`` for a canonical asset name.

    Args:
        canonical_name (str): The canonical asset name obtained from
            ``canonical_asset_name_tool``.

    Returns:
        int: The primary-key identifier used in the database tables.
    """

    return asset_id_from_name(canonical_name)


@_make_tool
def year_end_period_id_tool(fiscal_year: int) -> int:
    """Return the ``period_id`` corresponding to *31-December* of ``fiscal_year``.

    Args:
        fiscal_year (int): The fiscal year of interest (e.g., ``2008``).

    Returns:
        int: The identifier of the year-end reporting period.
    """

    return year_end_period_id(fiscal_year)


@_make_tool
def fetch_reported_amount_tool(canonical_asset_name_: str, period_id: int) -> float:
    """Fetch the reported amount (in *billions of USD*) for an asset & period.

    Args:
        canonical_asset_name_ (str): A canonical asset name, e.g.,
            "available-for-sale securities".
        period_id (int): A reporting-period identifier – typically obtained
            via ``year_end_period_id_tool``.

    Returns:
        float: The disclosed amount expressed in billions of dollars.
    """

    return fetch_reported_amount(canonical_asset_name_, period_id)


@_make_tool
def compute_difference_tool(later_amount: float, earlier_amount: float) -> float:
    """Compute ``later_amount − earlier_amount`` rounded to one decimal place.

    Args:
        later_amount (float): The more recent value.
        earlier_amount (float): The older value to subtract.

    Returns:
        float: The difference rounded to one decimal place.
    """

    return compute_difference(later_amount, earlier_amount)


@_make_tool
def format_financial_delta_tool(value: float) -> str:
    """Format a numeric delta per the company’s disclosure convention.

    Args:
        value (float): A numeric change such as ``-0.1``.

    Returns:
        str: The formatted string (e.g., "-.1" instead of "-0.1").
    """

    return format_financial_delta(value)


@_make_tool
def quarterly_average_amount_tool(alias_or_name: str, fiscal_year: int) -> float:
    """Return the average interim-quarter amount for an asset in a fiscal year.

    This is a *distractor* tool – it is **not** required for the optimal
    solution path but is exposed to illustrate that multiple tools are
    available.

    Args:
        alias_or_name (str): An alias or canonical asset name.
        fiscal_year (int): The fiscal year whose quarters (Mar, Jun, Sep)
            should be averaged.

    Returns:
        float: The average of the three interim-quarter amounts.
    """

    return quarterly_average_amount(alias_or_name, fiscal_year)


###############################################################################
# Public export consumed by agent_runner.py                                   #
###############################################################################

TOOLS = [
    list_all_known_asset_aliases_tool,
    canonical_asset_name_tool,
    asset_id_from_name_tool,
    year_end_period_id_tool,
    fetch_reported_amount_tool,
    compute_difference_tool,
    format_financial_delta_tool,
    quarterly_average_amount_tool,  # included for completeness
]
