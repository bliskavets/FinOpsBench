from __future__ import annotations

"""
tool_proxy.py
=============
Exposes the domain-specific helper functions found in *tools_augmented.py* to
HuggingFace’s **smolagents** framework.  Each wrapper is decorated with
`@smolagents.tools.tool` so that the agent-runner can automatically derive the
JSON schema and call them at runtime.

Only this file is imported by *agent_runner.py*:
    >>> from tool_proxy import TOOLS

Therefore it must export a **TOOLS** list containing the decorated Tool
objects.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    list_categories_for_classification,
    get_amount,
    sum_amounts_for_classification,
    read_year_summary,
    compute_percentage,
    get_short_term_only_total,
    list_noise_categories,
)

# ---------------------------------------------------------------------------
#  Wrapped tool functions
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which *any* disclosure data exist in the DB.

    Args:
    Returns:
        A list of fiscal years (e.g. ``[2004, 2005, 2006, 2007]``).
    """

    return list_available_years()


@_make_tool
def list_categories_for_classification_tool(year: int, classification: str) -> List[str]:
    """Return obligation category labels for a given year / classification.

    Args:
        year: Fiscal year of interest (e.g., ``2006``).
        classification: One of {``"long_term"``, ``"current_component"``,
            ``"short_term_only"``, ``"noise"``}.

    Returns:
        A list of category names that match the criteria.
    """

    return list_categories_for_classification(year, classification)


@_make_tool
def get_amount_tool(year: int, category_label: str) -> int:
    """Return the outstanding amount (in *thousands* of USD) for one obligation.

    Args:
        year: Fiscal year (e.g., ``2006``).
        category_label: Exact category description stored in the DB.

    Returns:
        Amount outstanding (thousands of USD).  When the (year, category)
        combination does not exist **0** is returned so that the JSON schema
        never exposes nulls.
    """

    val = get_amount(year, category_label)
    return 0 if val is None else val


@_make_tool
def sum_amounts_for_classification_tool(year: int, classification: str) -> int:
    """Aggregate the outstanding amounts for *all* obligations of the specified classification.

    Args:
        year: Fiscal year (e.g., ``2006``).
        classification: One of {``"long_term"``, ``"current_component"``,
            ``"short_term_only"``, ``"noise"``}.

    Returns:
        Sum of amounts (thousands of USD).  If no rows match, 0 is returned.
    """

    return sum_amounts_for_classification(year, classification)


@_make_tool
def read_year_summary_tool(year: int) -> Dict[str, int]:
    """Retrieve the pre-computed year-summary row when available.

    Args:
        year: Fiscal year (e.g., ``2006``).

    Returns:
        A mapping with keys ``{"total_outstanding": int, "current_component": int}``.
        When the year is absent an **empty dict** is returned.
    """

    summary = read_year_summary(year)
    return {} if summary is None else summary


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, precision: int = 2) -> float:
    """Compute *(numerator / denominator) × 100*.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        precision: Number of decimal places to round to (default ``2``).

    Returns:
        Percentage value rounded to ``precision`` decimal places.
    """

    return compute_percentage(numerator, denominator, precision)


@_make_tool
def get_short_term_only_total_tool(year: int) -> int:
    """Return the aggregate of obligations classified strictly as *short-term-only*.

    Args:
        year: Fiscal year (e.g., ``2006``).

    Returns:
        Sum of amounts (thousands of USD) where classification == ``"short_term_only"``.
    """

    return get_short_term_only_total(year)


@_make_tool
def list_noise_categories_tool(year: int) -> List[str]:
    """List category labels tagged as *noise* for the supplied fiscal year.

    Args:
        year: Fiscal year (e.g., ``2006``).

    Returns:
        List of category labels that are intentionally irrelevant/distracting.
    """

    return list_noise_categories(year)


# ---------------------------------------------------------------------------
#  Collection exported to agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    list_categories_for_classification_tool,
    get_amount_tool,
    sum_amounts_for_classification_tool,
    read_year_summary_tool,
    compute_percentage_tool,
    get_short_term_only_total_tool,
    list_noise_categories_tool,
]
