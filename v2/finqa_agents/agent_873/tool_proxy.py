from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes – under the ``TOOLS`` symbol – the complete list of
functions that the *smolagents* runtime will make available to the LLM
agent when ``agent_runner.py`` is executed.

Each business-logic helper defined in ``tools_augmented.py`` is wrapped with
smolagents' ``@tool`` decorator so that it can be invoked through the
standard JSON-based tool-calling interface supported by modern chat models.
"""

from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # renamed to avoid name clash
except ImportError as exc:  # pragma: no cover – provided by the eval harness
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (unwrapped)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_lease_types,
    get_lease_summary_ids_by_type,
    get_year_amount_pairs_for_summary,
    get_lease_amount_for_year,
    compute_percentage_change,
    get_operating_lease_amount_for_year,
    aggregate_total_expense_by_type,
)

###############################################################################
#                           Wrapper definitions                               #
###############################################################################

@_make_tool
def list_available_lease_types_tool() -> List[str]:
    """Return every lease category recorded in the database.

    Returns:
        list[str]: Distinct lease categories such as "operating lease" or
            "finance lease".
    """
    return list_available_lease_types()


@_make_tool
def get_lease_summary_ids_by_type_tool(lease_type: str) -> List[int]:
    """Obtain the internal *summary_id* values for a given lease category.

    Args:
        lease_type (str): The lease category of interest, e.g. "operating lease".

    Returns:
        list[int]: One or more identifiers to be used in subsequent calls when
            fetching yearly amounts.
    """
    return get_lease_summary_ids_by_type(lease_type)


@_make_tool
def get_year_amount_pairs_for_summary_tool(summary_id: int) -> List[Tuple[int, float]]:
    """Return all (year, amount-in-millions) pairs for the specified summary.

    Args:
        summary_id (int): Identifier obtained from
            ``get_lease_summary_ids_by_type_tool``.

    Returns:
        list[tuple[int, float]]: Each tuple contains (fiscal_year, amount_million).
    """
    return get_year_amount_pairs_for_summary(summary_id)


@_make_tool
def get_lease_amount_for_year_tool(summary_id: int, year: int) -> float:
    """Retrieve the lease-expense figure for a single fiscal year.

    Args:
        summary_id (int): Identifier representing a lease category summary.
        year (int): Fiscal year of interest, e.g. 2012.

    Returns:
        float: Lease expense (millions USD) for the given year and summary.
    """
    return get_lease_amount_for_year(summary_id, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The newer data point.
        old_value (float): The older data point used as the base.

    Returns:
        float: Percentage change expressed as a positive or negative number.
    """
    return compute_percentage_change(new_value, old_value)


@_make_tool
def get_operating_lease_amount_for_year_tool(year: int) -> float:
    """Shortcut to directly fetch the operating-lease amount for a year.

    Args:
        year (int): Fiscal year, e.g. 2011.

    Returns:
        float: Operating-lease expense (millions USD) for the specified year.
    """
    return get_operating_lease_amount_for_year(year)


@_make_tool
def aggregate_total_expense_by_type_tool(lease_type: str) -> Dict[int, float]:
    """Aggregate total lease expense by fiscal year for a given lease category.

    Args:
        lease_type (str): Lease category such as "finance lease".

    Returns:
        dict[int, float]: Mapping of {year → aggregated amount in millions}.
    """
    return aggregate_total_expense_by_type(lease_type)

###############################################################################
#                         List exposed to the runner                          #
###############################################################################

TOOLS = [
    list_available_lease_types_tool,
    get_lease_summary_ids_by_type_tool,
    get_year_amount_pairs_for_summary_tool,
    get_lease_amount_for_year_tool,
    compute_percentage_change_tool,
    get_operating_lease_amount_for_year_tool,
    aggregate_total_expense_by_type_tool,
]
