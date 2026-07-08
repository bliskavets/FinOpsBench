from __future__ import annotations

"""tool_proxy.py
This module re-exports the helpers found in *tools_augmented.py* but wraps them
with the ``@tool`` decorator from HuggingFace’s *smolagents* package so that a
``ToolCallingAgent`` (see agent_runner.py) can invoke them.

Important: the *smolagents* JSON-schema generator is strict – **every parameter**
of every tool function must be documented in the docstring.  If a parameter is
missing, an exception will be raised at import time.  Therefore each callable
below includes an exhaustive ``Args:`` section.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_segments,
    list_all_categories,
    get_amount,
    compute_category_share,
    get_marketing_spend,
    get_random_financial_metric,
)

###############################################################################
# Core, task-relevant tools
###############################################################################

@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return all business-segment names stored in the finance database.

    Returns:
        A list of segment names, e.g. ``["Alumina", "Aerospace"]``.
    """

    return list_all_segments()


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every revenue / cost category stored in the database.

    Returns:
        A list of category names such as ``"intersegment sales"`` or
        ``"marketing spend"``.
    """

    return list_all_categories()


@_make_tool
def get_amount_tool(segment: str, category: str, year: int) -> float:
    """Fetch the *amount* (in millions of USD) for the given data point.

    Args:
        segment: Business-segment name (e.g., ``"Alumina"``).
        category: Financial category (e.g., ``"intersegment sales"``).
        year: Fiscal year (e.g., ``2014``).

    Returns:
        The requested dollar amount as a ``float``.
    """

    return get_amount(segment, category, year)


@_make_tool
def compute_category_share_tool(
    segment: str,
    numerator_category: str,
    denominator_category: str,
    year: int,
) -> float:
    """Compute the percentage share (0-100) of one category relative to another.

    Args:
        segment: Business-segment name (e.g., ``"Alumina"``).
        numerator_category: Category used as the numerator (e.g.,
            ``"intersegment sales"``).
        denominator_category: Category used as the denominator (e.g.,
            ``"total sales"``).
        year: Fiscal year (e.g., ``2013``).

    Returns:
        The share expressed as a percentage, rounded to four decimal places.
    """

    return compute_category_share(segment, numerator_category, denominator_category, year)

###############################################################################
# Supplementary / distraction tools
###############################################################################

@_make_tool
def get_marketing_spend_tool(segment: str, year: int) -> float:
    """Return the marketing-spend figure for a segment and year (decoy tool).

    Args:
        segment: Business-segment name for which to retrieve marketing spend.
        year: Fiscal year of interest.

    Returns:
        Marketing spend in millions of USD.
    """

    return get_marketing_spend(segment, year)


@_make_tool
def get_random_financial_metric_tool(segment: str, year: int) -> float:
    """Return a meaningless random financial metric (pure distraction).

    Args:
        segment: Arbitrary business-segment name (input is accepted as-is).
        year: Fiscal year which seeds the random number generation.

    Returns:
        A random ``float`` value that holds **no analytical significance**.
    """

    return get_random_financial_metric(segment, year)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_segments_tool,
    list_all_categories_tool,
    get_amount_tool,
    compute_category_share_tool,
    get_marketing_spend_tool,
    get_random_financial_metric_tool,
]
