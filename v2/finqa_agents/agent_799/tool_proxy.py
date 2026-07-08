from __future__ import annotations

"""Tool proxy for *smolagents*.

This module exposes the same callable utilities defined in *tools_augmented.py*
wrapped with the `@_make_tool` decorator so that the HuggingFace *smolagents*
`ToolCallingAgent` (instantiated inside *agent_runner.py*) can discover and call
them.  Only a thin wrapper is added – the underlying business-logic lives in
*tools_augmented.py*.
"""

from typing import List, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helpers from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_classes_for_year,
    get_total_dividends_millions,
    list_dividend_declaration_ids,
    get_dividend_rate_id,
    get_dividend_rate_amount_usd,
    list_performance_indices,
    get_index_values,
)

###############################################################################
# Wrapper functions – each one is a *tool* the agent may call                 #
###############################################################################

@_make_tool
def list_share_classes_for_year_tool(fiscal_year: int) -> List[str]:
    """Return all share-class names that have dividend declarations in *fiscal_year*.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., ``2012``).

    Returns:
        A list such as ``["common", "preferred"]``.
    """

    return list_share_classes_for_year(fiscal_year)


@_make_tool
def get_total_dividends_millions_tool(fiscal_year: int, share_class: str) -> float:
    """Return aggregate dividends (in **millions** USD) for the given year/class.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., ``2012``).
        share_class: Share class label (e.g., ``"common"``).

    Returns:
        Total dividends expressed in millions of USD.
    """

    return get_total_dividends_millions(fiscal_year, share_class)


@_make_tool
def list_dividend_declaration_ids_tool(fiscal_year: int, share_class: str) -> List[int]:
    """List the declaration IDs for dividends of a given year & share class.

    Args:
        fiscal_year: Four-digit fiscal year.
        share_class: Share class label.

    Returns:
        A list of integer ``decl_id`` values ordered by quarter.
    """

    return list_dividend_declaration_ids(fiscal_year, share_class)


@_make_tool
def get_dividend_rate_id_tool(declaration_id: int) -> int:
    """Return the foreign-key ``rate_id`` linked to a dividend *declaration*.

    Args:
        declaration_id: Primary-key from ``dividend_declarations``.

    Returns:
        Corresponding ``rate_id``.
    """

    return get_dividend_rate_id(declaration_id)


@_make_tool
def get_dividend_rate_amount_usd_tool(rate_id: int) -> float:
    """Return the per-share dividend amount (USD) referenced by ``rate_id``.

    Args:
        rate_id: Primary-key from ``dividend_rates``.

    Returns:
        Per-share dividend amount in USD.
    """

    return get_dividend_rate_amount_usd(rate_id)

###############################################################################
# Supplementary / distraction tools – irrelevant to the optimal solution     #
###############################################################################

@_make_tool
def list_performance_indices_tool() -> List[str]:
    """Return the names of stock / industry indices stored in the database.

    Included only as a distraction; not required for dividend computation.
    """

    return list_performance_indices()


@_make_tool
def get_index_values_tool(index_name: str, limit: int = 5) -> List[List[Any]]:
    """Fetch up to *limit* (date, value) pairs for a given performance index.

    Args:
        index_name: Index label obtained from ``list_performance_indices``.
        limit: Maximum number of rows to return (default 5).

    Returns:
        A list of ``[date_iso, value_float]`` pairs.
    """

    return get_index_values(index_name, limit)

###############################################################################
# Public TOOLS list – imported by *agent_runner.py*                           #
###############################################################################

TOOLS = [
    list_share_classes_for_year_tool,
    get_total_dividends_millions_tool,
    list_dividend_declaration_ids_tool,
    get_dividend_rate_id_tool,
    get_dividend_rate_amount_usd_tool,
    # Distractors
    list_performance_indices_tool,
    get_index_values_tool,
]
