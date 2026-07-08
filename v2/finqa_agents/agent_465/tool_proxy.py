"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the public helpers from *tools_augmented.py* as smolagents-compatible
callable tools.  Each wrapper must have a Google-style docstring so that
*smolagents* can automatically derive an appropriate JSON schema.
"""
from __future__ import annotations

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain helpers – the real logic lives inside *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_types,
    filter_plan_names_by_keywords,
    list_all_period_labels,
    get_period_metadata,
    get_period_labels_between,
    get_payment_amount,
    get_total_payment_for_plan,
    get_total_payment_for_plan_between_years,
    get_plan_currency,
    get_random_financial_tip,
)

###############################################################################
# Tool wrappers – each function is decorated with @_make_tool so that
# *smolagents* can build a JSON schema from the docstring + type hints.
###############################################################################


@_make_tool
def list_plan_types_tool() -> List[str]:
    """Return all benefit-plan names present in the database."""

    return list_plan_types()


@_make_tool
def filter_plan_names_by_keywords_tool(keywords: List[str]) -> List[str]:
    """Filter plan names by a list of *case-insensitive* keywords.

    Args:
        keywords: Every supplied word must appear (case-insensitive) in the
            candidate plan name for it to be considered a match.

    Returns:
        A (possibly empty) list of matching plan names.
    """

    return filter_plan_names_by_keywords(keywords)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """List every stored period label (single years or multi-year buckets)."""

    return list_all_period_labels()


@_make_tool
def get_period_metadata_tool(label: str) -> Optional[Dict[str, int]]:
    """Retrieve the metadata for a given period label.

    Args:
        label: Period label, e.g. "2023_2027".

    Returns:
        A dict with keys ``start_year`` and ``end_year`` or ``None`` if the
        supplied label does not exist.
    """

    return get_period_metadata(label)


@_make_tool
def get_period_labels_between_tool(start_year: int, end_year: int) -> List[str]:
    """Return all period labels that overlap the inclusive year window.

    Args:
        start_year: First calendar year of the window (inclusive).
        end_year:   Last calendar year of the window (inclusive).

    Returns:
        A list of period labels whose coverage intersects the specified window.
    """

    return get_period_labels_between(start_year, end_year)


@_make_tool
def get_payment_amount_tool(plan_name: str, period_label: str) -> Optional[float]:
    """Fetch the payment amount (in millions USD) for a plan/period pair.

    Args:
        plan_name:    Full benefit-plan name as stored in the DB.
        period_label: Exact period label (e.g. "2018" or "2023_2027").

    Returns:
        The amount in millions of USD, or ``None`` if the record is absent.
    """

    return get_payment_amount(plan_name, period_label)


@_make_tool
def get_total_payment_for_plan_tool(plan_name: str, period_labels: List[str]) -> float:
    """Sum payment amounts for a plan across several period labels.

    Args:
        plan_name:     Benefit-plan name.
        period_labels: List of period labels to aggregate.

    Returns:
        The total payment (in millions USD) for the specified plan/period set.
    """

    return get_total_payment_for_plan(plan_name, period_labels)


@_make_tool
def get_total_payment_for_plan_between_years_tool(plan_name: str, start_year: int, end_year: int) -> float:
    """Aggregate payments for a plan across all periods overlapping a window.

    Args:
        plan_name:  Full benefit-plan name.
        start_year: First year of the interval (inclusive).
        end_year:   Last year of the interval (inclusive).

    Returns:
        The aggregated amount in millions of USD.
    """

    return get_total_payment_for_plan_between_years(plan_name, start_year, end_year)


# ---------------------------------------------------------------------------
# Supplemental / distraction tools – not required for the optimal reasoning
# path but exposed for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def get_plan_currency_tool(plan_name: str) -> str:
    """Return the ISO currency code for a plan (always "USD").

    Args:
        plan_name: Full benefit-plan name.

    Returns:
        The ISO currency code for the plan’s stored amounts.
    """

    return get_plan_currency(plan_name)


@_make_tool
def get_random_financial_tip_tool() -> str:
    """Return a random – and entirely irrelevant – financial wellness tip."""

    return get_random_financial_tip()


# ---------------------------------------------------------------------------
# The list of callable tools – *agent_runner.py* imports this symbol.
# ---------------------------------------------------------------------------

TOOLS = [
    list_plan_types_tool,
    filter_plan_names_by_keywords_tool,
    list_all_period_labels_tool,
    get_period_metadata_tool,
    get_period_labels_between_tool,
    get_payment_amount_tool,
    get_total_payment_for_plan_tool,
    get_total_payment_for_plan_between_years_tool,
    get_plan_currency_tool,
    get_random_financial_tip_tool,
]