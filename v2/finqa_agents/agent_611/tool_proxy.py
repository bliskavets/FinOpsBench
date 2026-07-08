from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions from ``tools_augmented.py`` as *smolagents* tools.
Each wrapper provides a *fully-described* docstring so that **smolagents** can
successfully build a JSON schema for the function signature.

The list ``TOOLS`` is imported by :pyfile:`agent_runner.py` when constructing
its ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_snapshot_years,
    get_snapshot_id,
    list_period_labels,
    get_period_payment,
    calculate_percentage,
    compute_average_payment_excl_total,  # ← distraction – not required but exposed
)

###############################################################################
#                                ──  Wrappers  ──                            #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the legal names of **all** companies stored in the lease database.

    Args:
        None
    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """

    return list_companies()


@_make_tool
def list_snapshot_years_tool(company_name: str) -> List[int]:
    """List the fiscal (``as_of_year``) values for which *company_name* has a
    lease snapshot.

    Args:
        company_name (str): Exact legal name of the company (must match DB).
    Returns:
        List[int]: Sorted list of years (e.g. ``[2015, 2016, 2017]``).
    """

    return list_snapshot_years(company_name)


@_make_tool
def get_snapshot_id_tool(company_name: str, as_of_year: int) -> int:
    """Retrieve the unique ``snapshot_id`` that identifies the disclosure
    belonging to *company_name* and *as_of_year*.

    Args:
        company_name (str): Exact legal name of the company.
        as_of_year (int): Fiscal year represented by the snapshot (e.g. ``2016``).
    Returns:
        int: Internal identifier that can be passed to other tools.
    """

    return get_snapshot_id(company_name, as_of_year)


@_make_tool
def list_period_labels_tool(snapshot_id: int, exclude_total: bool = False) -> List[str]:
    """Enumerate period labels contained in a lease snapshot.

    Args:
        snapshot_id (int): Identifier obtained from :pyfunc:`get_snapshot_id_tool`.
        exclude_total (bool, optional): If *True*, omit the aggregate "total"
            row from the output. Defaults to *False*.
    Returns:
        List[str]: Labels in disclosure order (e.g. ``["2017", "2018", ...]``).
    """

    return list_period_labels(snapshot_id, exclude_total)


@_make_tool
def get_period_payment_tool(snapshot_id: int, period_label: str) -> float:
    """Return the disclosed *payment amount* for a given period within a snapshot.

    Args:
        snapshot_id (int): Lease snapshot identifier.
        period_label (str): Period of interest (e.g. ``"2018"`` or
            ``"2022 – thereafter"``).
    Returns:
        float: Payment amount expressed in **millions** of USD.
    """

    return get_period_payment(snapshot_id, period_label)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Convert ``numerator / denominator`` into a human-readable percentage.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator of the fraction.
        round_to (int, optional): Number of decimal places to round the result
            to. ``0`` (default) yields an integer percentage like ``"15%"``.
    Returns:
        str: Percentage formatted as a string with a trailing ``%`` symbol.
    """

    return calculate_percentage(numerator, denominator, round_to)


# ---------------------------------------------------------------------------
# Distraction helper – not required for the optimal reasoning path.
# ---------------------------------------------------------------------------


@_make_tool
def compute_average_payment_excl_total_tool(snapshot_id: int) -> float:
    """Compute the arithmetic *mean* of the period payments inside a snapshot,
    excluding the aggregate "total" row.

    Args:
        snapshot_id (int): Lease snapshot identifier.
    Returns:
        float: Average payment amount (millions USD) across the periods.
    """

    return compute_average_payment_excl_total(snapshot_id)


###############################################################################
#                             ──  Public API  ──                             #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_snapshot_years_tool,
    get_snapshot_id_tool,
    list_period_labels_tool,
    get_period_payment_tool,
    calculate_percentage_tool,
    compute_average_payment_excl_total_tool,  # decoy
]
