"""tool_proxy.py
=================
Expose helper functions from *tools_augmented.py* as SmolAgent-compatible
.tools.  Each wrapper is decorated with `@_make_tool`, and every docstring
follows the (Google-style) format expected by *smolagents* so that a JSON
schema can be derived automatically.
"""
from __future__ import annotations

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions imported from the augmented tools library
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    filter_instruments_by_debt_type,
    list_unique_maturity_labels,
    identify_current_maturity_labels,
    get_maturity_amounts_for_instrument,
    get_aggregate_amount_for_debt_type_and_maturity,
    get_total_debt_for_debt_type,
    get_average_interest_rate,
    get_total_recourse_debt,
)

###############################################################################
# Wrapper functions registered as smolagents Tools                            #
###############################################################################

@_make_tool
def list_all_instruments_tool() -> List[tuple]:
    """Return every debt instrument stored in the system.

    Returns:
        List[tuple]: Each tuple is ``(id, name, debt_type)``.
    """

    return list_all_instruments()


@_make_tool
def filter_instruments_by_debt_type_tool(debt_type: str) -> List[int]:
    """Return instrument IDs that match the specified debt type.

    Args:
        debt_type: Debt classification to filter on. Accepts either
            ``"non-recourse"`` or ``"recourse"`` (case-insensitive).

    Returns:
        List[int]: Primary-key IDs of matching instruments.
    """

    return filter_instruments_by_debt_type(debt_type)


@_make_tool
def list_unique_maturity_labels_tool() -> List[str]:
    """List all distinct maturity labels present in the dataset.

    Returns:
        List[str]: Labels such as ``["2011", "2012", "thereafter", ...]``.
    """

    return list_unique_maturity_labels()


@_make_tool
def identify_current_maturity_labels_tool(as_of_year: int) -> List[str]:
    """Identify which maturity labels are *current* for a fiscal year-end.

    Args:
        as_of_year: Fiscal year-end (e.g. 2010).  Labels equal to
            ``as_of_year + 1`` are considered current and returned.

    Returns:
        List[str]: A list of maturity labels that count as current.
    """

    return identify_current_maturity_labels(as_of_year)


@_make_tool
def get_maturity_amounts_for_instrument_tool(instrument_id: int) -> Dict[str, float]:
    """Retrieve the maturity schedule for one instrument.

    Args:
        instrument_id: Primary-key ID of the instrument whose schedule is
            requested.

    Returns:
        Dict[str, float]: Mapping ``{maturity_label: amount_millions}``.
    """

    return get_maturity_amounts_for_instrument(instrument_id)


@_make_tool
def get_aggregate_amount_for_debt_type_and_maturity_tool(
    debt_type: str, maturity_label: str
) -> float:
    """Return the aggregate amount for a debt type at a given maturity label.

    Args:
        debt_type: Either ``"non-recourse"`` or ``"recourse"``.
        maturity_label: The maturity bucket to aggregate (e.g. ``"2011"`` or
            ``"thereafter"``).

    Returns:
        float: Total amount (in millions of USD) across matching instruments.
    """

    return get_aggregate_amount_for_debt_type_and_maturity(debt_type, maturity_label)


@_make_tool
def get_total_debt_for_debt_type_tool(debt_type: str) -> float:
    """Return the total outstanding amount for the specified debt type.

    Args:
        debt_type: Debt classification (``"non-recourse"`` or ``"recourse"``).

    Returns:
        float: Sum of all maturity buckets (in millions USD) for the given
        debt type.
    """

    return get_total_debt_for_debt_type(debt_type)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################

@_make_tool
def get_average_interest_rate_tool() -> float:
    """Return the weighted-average borrowing rate (informational only).

    Returns:
        float: Weighted-average interest rate (e.g. ``3.24``).
    """

    return get_average_interest_rate()


@_make_tool
def get_total_recourse_debt_tool() -> float:
    """Return total outstanding *recourse* debt (noise tool).

    Returns:
        float: Aggregate recourse debt (in millions USD).
    """

    return get_total_recourse_debt()

###############################################################################
# Public TOOLS list consumed by agent_runner.py                              #
###############################################################################

TOOLS = [
    list_all_instruments_tool,
    filter_instruments_by_debt_type_tool,
    list_unique_maturity_labels_tool,
    identify_current_maturity_labels_tool,
    get_maturity_amounts_for_instrument_tool,
    get_aggregate_amount_for_debt_type_and_maturity_tool,
    get_total_debt_for_debt_type_tool,
    get_average_interest_rate_tool,
    get_total_recourse_debt_tool,
]
