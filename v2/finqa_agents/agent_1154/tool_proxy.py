from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every public helper from *tools_augmented.py* as a *smolagents* tool.

The *smolagents* library generates an OpenAI-style JSON schema out of each
function's signature **and** its docstring.  Therefore *every* decorated
wrapper **must** contain a well-formed docstring that explicitly documents all
parameters under an "Args:" (or "Parameters:") section and the return value
under a "Returns:" section.  If even one argument is missing the library will
raise a `DocstringParsingException` – exactly the failure we saw in the
traceback.

The helpers below are thin pass-through wrappers; their only purpose is to
provide the required docstrings.  The actual business logic lives in
`tools_augmented.py`.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific utility functions (real logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_components_for_category,
    get_component_amount,
    get_total_amount,
    sum_numbers,
    compute_percentage,
    get_random_comment_snippet,
    list_regulatory_events,
)

# ---------------------------------------------------------------------------
# Decorator – fall back to a no-op if *smolagents* is unavailable (e.g. during
# offline unit-tests).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover

    def _make_tool(fn):  # type: ignore
        """Fallback decorator that simply returns the original function."""

        return fn

###############################################################################
#                                WRAPPERS                                     #
###############################################################################

@_make_tool
def list_components_for_category_tool(category_name: str) -> List[str]:
    """Return all component *sub-accounts* that belong to the given category.

    Args:
        category_name: The exact name of the liability category (case-insensitive),
            for example ``"removal costs recovered through rates"``.

    Returns:
        A list containing the *names* of every component that the category
        comprises.  The list is sorted alphabetically for determinism.
    """

    return list_components_for_category(category_name)


@_make_tool
def get_component_amount_tool(year: int, component_name: str) -> Optional[float]:
    """Retrieve the dollar amount recorded for a specific *(year, component)* pair.

    Args:
        year: Fiscal year expressed as an integer (e.g. ``2015``).
        component_name: The exact component name as returned by
            :pyfunc:`list_components_for_category_tool`.

    Returns:
        The monetary amount (float).  If the combination does not exist in the
        database the function returns ``None``.
    """

    return get_component_amount(year, component_name)


@_make_tool
def get_total_amount_tool(
    year: int, total_type: str = "total regulatory liabilities"
) -> Optional[float]:
    """Fetch a pre-aggregated total figure for the specified year.

    Args:
        year: Fiscal year for which the total is requested (e.g. ``2015``).
        total_type: String that identifies which total to retrieve.
            Defaults to ``"total regulatory liabilities"``.

    Returns:
        The requested total amount as a float, or ``None`` if the row is not
        found in the database.
    """

    return get_total_amount(year, total_type)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of ``numbers``.

    Args:
        numbers: A list of numeric values.

    Returns:
        The sum of the numbers as a float.
    """

    return sum_numbers(numbers)


@_make_tool
def compute_percentage_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> Optional[float]:
    """Compute ``numerator / denominator`` as a percentage.

    Args:
        numerator: The value that forms the *top* of the fraction.
        denominator: The value that forms the *bottom* of the fraction.  If it
            is ``0`` the function returns ``None`` to avoid division-by-zero.
        decimals: Number of decimal places to round the result to.  Defaults
            to ``1``.

    Returns:
        ``None`` if ``denominator`` is zero, otherwise the percentage rounded
        to the requested precision.
    """

    return compute_percentage(numerator, denominator, decimals)


# -----------------------------  Distractors  ---------------------------------

@_make_tool
def get_random_comment_snippet_tool() -> str:
    """Return a random comment string (irrelevant to the financial calculation).

    Args:
    Returns:
        A random comment pulled from the internal commentary table.
    """

    return get_random_comment_snippet()


@_make_tool
def list_regulatory_events_tool(limit: int = 5) -> List[str]:
    """List recent regulatory events contained in the database (noise only).

    Args:
        limit: Maximum number of event descriptions to return.  Defaults to ``5``.

    Returns:
        A list of textual event descriptions ordered with the most recent first.
    """

    return list_regulatory_events(limit)

###############################################################################
#                               PUBLIC LIST                                   #
###############################################################################

TOOLS = [
    list_components_for_category_tool,
    get_component_amount_tool,
    get_total_amount_tool,
    sum_numbers_tool,
    compute_percentage_tool,
    get_random_comment_snippet_tool,  # decoy
    list_regulatory_events_tool,      # decoy
]
