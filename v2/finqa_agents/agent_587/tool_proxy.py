from __future__ import annotations

"""Proxy module that exposes *smolagents*-compatible tool objects.

Each wrapper below decorates a domain helper from ``tools_augmented.py`` so
that it advertises an explicit JSON schema (courtesy of the
``@smolagents.tools.tool`` decorator).  The exported ``TOOLS`` list is
imported by *agent_runner.py* and passed straight to a ``ToolCallingAgent``.
"""

from typing import List, Optional

from tools_augmented import (
    get_year_id,
    list_available_balance_metrics,
    get_balance_amount,
    list_liability_types,
    get_liability_amount,
    get_share_repurchase_cost,
    get_random_noise_metric,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core analytical tools – required to compute the final answer
###############################################################################


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Convert a calendar year (e.g. 2015) to its internal surrogate key.

    Args:
        calendar_year (int): Four-digit calendar year.

    Returns:
        int: Value of ``dim_year.year_id`` corresponding to *calendar_year*.
    """

    return get_year_id(calendar_year)


@_make_tool
def list_available_balance_metrics_tool(year_id: int) -> List[str]:
    """List reconciliation metrics stored for a given *year_id*.

    Args:
        year_id (int): Surrogate key obtained via ``get_year_id_tool``.

    Returns:
        List[str]: Sorted metric names such as ``"balance_dec31"``.
    """

    return list_available_balance_metrics(year_id)


@_make_tool
def get_balance_amount_tool(year_id: int, metric: str) -> int:
    """Return the amount (in millions USD) for a reconciliation *metric*.

    Args:
        year_id (int): Surrogate key for the fiscal year.
        metric (str): Metric identifier (e.g., ``"balance_dec31"``).

    Returns:
        int: Amount in **millions** of U.S. dollars.
    """

    return get_balance_amount(year_id, metric)


@_make_tool
def list_liability_types_tool(year_id: int) -> List[str]:
    """List liability categories recorded for the specified *year_id*.

    Args:
        year_id (int): Surrogate key from ``get_year_id_tool``.

    Returns:
        List[str]: Liability category strings (e.g., ``"effective_tax_rate_impact"``).
    """

    return list_liability_types(year_id)


@_make_tool
def get_liability_amount_tool(year_id: int, liability_type: str) -> int:
    """Retrieve a liability disclosure figure (in millions USD).

    Args:
        year_id (int): Surrogate key referencing the year.
        liability_type (str): Value returned by ``list_liability_types_tool``.

    Returns:
        int: Liability amount in millions of U.S. dollars.
    """

    return get_liability_amount(year_id, liability_type)

###############################################################################
# Supplementary / distraction tools – NOT required for the optimal solution
###############################################################################


@_make_tool
def get_share_repurchase_cost_tool(calendar_year: int) -> Optional[float]:
    """Return share-repurchase cost for a year (decoy helper).

    Args:
        calendar_year (int): Fiscal year (e.g., 2015).

    Returns:
        Optional[float]: Cost in millions of USD, or ``None`` if absent.
    """

    return get_share_repurchase_cost(calendar_year)


@_make_tool
def get_random_noise_metric_tool(year_id: int, metric: str) -> Optional[float]:
    """Fetch an arbitrary noise metric – has no analytical value.

    Args:
        year_id (int): Surrogate key for the year.
        metric (str): Noise metric identifier (e.g., ``"alpha"``).

    Returns:
        Optional[float]: Numeric value or ``None`` when missing.
    """

    return get_random_noise_metric(year_id, metric)


###############################################################################
# Registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_year_id_tool,
    list_available_balance_metrics_tool,
    get_balance_amount_tool,
    list_liability_types_tool,
    get_liability_amount_tool,
    get_share_repurchase_cost_tool,
    get_random_noise_metric_tool,
]
