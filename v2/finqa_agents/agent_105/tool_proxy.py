from __future__ import annotations

"""
tool_proxy.py
-------------
A *smolagents* compatible façade that exposes the domain-specific helper
functions found in ``tools_augmented.py`` as JSON-callable *tools*.

The ``@_make_tool`` decorator supplied by *smolagents* inspects each
function’s docstring in order to build an OpenAI-function-calling JSON
schema.  **Every parameter mentioned in the signature must be documented
explicitly in the docstring**, otherwise schema generation will fail – this
was the cause of the previous crash.

The external script ``agent_runner.py`` simply imports the list ``TOOLS``
defined below, so that is all we need to expose.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_core_reorganization_categories,
    list_all_available_categories,
    get_reorganization_amount,
    sum_amounts,
    compute_percentage,
)

###############################################################################
# Tool wrappers – each low-level function is wrapped so a ToolCallingAgent can
# invoke it.  Docstrings are fully specified so that *smolagents* can derive
# the JSON schema without errors.
###############################################################################


@_make_tool
def list_core_reorganization_categories_tool() -> List[str]:
    """Return the canonical list of re-organisation category keys.

    These five keys are the components management uses to calculate total
    re-organisation costs (e.g. ``"labour_related_deemed_claim"``).

    Returns:
        A list of category-key strings.
    """

    return list_core_reorganization_categories()


@_make_tool
def list_all_available_categories_tool() -> List[str]:
    """Return **all** category keys present in the database.

    The list includes distractor categories that are *not* part of total
    re-organisation costs.

    Returns:
        A list of every category-key string stored in the database.
    """

    return list_all_available_categories()


@_make_tool
def get_reorganization_amount_tool(year: int, category_key: str) -> float:
    """Return the amount (in millions USD) for a specific category in a year.

    Args:
        year: Fiscal year for which the figure is requested (e.g. ``2013``).
        category_key: The category key string, such as
            ``"labour_related_deemed_claim"``.

    Returns:
        The reported amount in **millions** of U.S. dollars.
    """

    return get_reorganization_amount(year, category_key)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Compute the arithmetic sum of a list of numeric amounts.

    Args:
        amounts: A list of floating-point values to be added together.

    Returns:
        The total of the supplied amounts.
    """

    return sum_amounts(amounts)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute *numerator / denominator × 100* and format the result.

    Args:
        numerator: The value that appears in the numerator of the fraction.
        denominator: The value that appears in the denominator of the
            fraction.  Must be non-zero.
        precision: Number of decimal places to include in the formatted
            percentage string (default ``1``).

    Returns:
        A percentage string such as ``"65.3%"``.
    """

    return compute_percentage(numerator, denominator, precision=precision)


# ---------------------------------------------------------------------------
# Public list of tool objects – order is irrelevant for *smolagents*.
# ---------------------------------------------------------------------------

TOOLS = [
    list_core_reorganization_categories_tool,
    list_all_available_categories_tool,  # included even though it is a decoy
    get_reorganization_amount_tool,
    sum_amounts_tool,
    compute_percentage_tool,
]
