from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain tools to HuggingFace's **smolagents**
framework via the `@tool` decorator.  The list `TOOLS` is imported by
`agent_runner.py` which expects a *list of smolagents Tool objects*.

Each wrapper contains a complete Google-style docstring so that smolagents can
successfully auto-generate JSON schemas at run-time.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_categories_by_status,
    get_metric_value,
    add_numbers,
    subtract_numbers,
)

###############################################################################
# Wrapper functions (decorated so the agent can *call* them)
###############################################################################

@_make_tool
def list_plan_categories_by_status_tool(approval_status: str) -> List[str]:
    """Return every plan-category name whose approval_status matches.

    Args:
        approval_status: One of "approved", "not approved", or "terminated".

    Returns:
        A list containing all plan-category strings that carry the specified
        approval status.
    """
    return list_plan_categories_by_status(approval_status)


@_make_tool
def get_metric_value_tool(
    plan_category: str,
    fiscal_year: int,
    metric_name: str,
) -> Union[int, float]:
    """Retrieve a single numeric metric for a plan category & fiscal year.

    Args:
        plan_category: Human-readable label of the plan category (e.g. the full
            string "equity compensation plans approved by security holders").
        fiscal_year:   Fiscal year of interest (e.g. 2009).
        metric_name:   Metric identifier – one of "shares_to_be_issued",
            "securities_remaining" or "weighted_avg_exercise_price".

    Returns:
        For share-count metrics an ``int``; for price metrics a ``float``.
    """
    return get_metric_value(plan_category, fiscal_year, metric_name)


@_make_tool
def add_numbers_tool(first: Union[int, float], second: Union[int, float]) -> Union[int, float]:
    """Return the arithmetic sum of *first* and *second*.

    Args:
        first:  First addend (integer or float).
        second: Second addend (integer or float).

    Returns:
        The numeric result of ``first + second`` (same type as inputs).
    """
    return add_numbers(first, second)


@_make_tool
def subtract_numbers_tool(minuend: Union[int, float], subtrahend: Union[int, float]) -> Union[int, float]:
    """Return *minuend – subtrahend*.

    Args:
        minuend:     Value from which *subtrahend* is subtracted.
        subtrahend:  Value to subtract.

    Returns:
        The arithmetic difference (integer or float).
    """
    return subtract_numbers(minuend, subtrahend)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_plan_categories_by_status_tool,
    get_metric_value_tool,
    add_numbers_tool,
    subtract_numbers_tool,
]
