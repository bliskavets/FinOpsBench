from __future__ import annotations

"""tool_proxy.py
--------------------------------------------------
Bridge module that exposes the domain helpers defined in
*tools_augmented.py* as *smolagents*-compatible Tool objects.

The `agent_runner.py` script simply imports `TOOLS` from this file and
hands them to a `ToolCallingAgent`, so we only need to wrap each raw
helper with the `@_make_tool` decorator and collect them into the list
expected by the runner.
"""

from typing import Any, Dict, List, Optional

from tools_augmented import (
    list_property_categories,
    get_property_category_id,
    count_properties_by_category_id,
    sum_integers,
    get_financial_summary,
    list_tenants_with_rating,
)

# ---------------------------------------------------------------------------
# smolagents integration
# ---------------------------------------------------------------------------

try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Core tools (needed for the correct reasoning path)
# ---------------------------------------------------------------------------

@_make_tool
def list_property_categories_tool() -> List[Dict[str, Any]]:
    """Return all property categories present in the database.

    Returns:
        A list where each element is a dict with keys ``id`` and ``name``.
    """

    return list_property_categories()


@_make_tool
def get_property_category_id_tool(category_name: str) -> Optional[int]:
    """Translate a human-readable *category_name* to its internal numeric ID.

    Args:
        category_name: Name of the property category (case-insensitive).

    Returns:
        The integer primary-key ID for *category_name*, or ``None`` if the
        category does not exist in the database.
    """

    return get_property_category_id(category_name)


@_make_tool
def count_properties_by_category_id_tool(category_id: int) -> int:
    """Count how many individual property assets belong to *category_id*.

    Args:
        category_id: Numeric ID as returned by ``get_property_category_id_tool``.

    Returns:
        The number of rows in ``property_asset`` whose ``category_id`` matches
        the supplied value.
    """

    return count_properties_by_category_id(category_id)


@_make_tool
def sum_integers_tool(values: List[int]) -> int:
    """Return the arithmetic sum of the integers provided in *values*.

    Args:
        values: List of integers to be summed.

    Returns:
        The integer total of all items in *values*.
    """

    return sum_integers(values)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – exposed for completeness
# ---------------------------------------------------------------------------

@_make_tool
def get_financial_summary_tool(category_name: str, fiscal_year: int) -> Dict[str, Any]:
    """Retrieve the Net Operating Income (NOI) for a category/year combo.

    Args:
        category_name: Property category (human-readable).
        fiscal_year: Fiscal year (e.g., 2017).

    Returns:
        A dict containing ``category_name``, ``fiscal_year`` and ``noi``.
    """

    return get_financial_summary(category_name, fiscal_year)


@_make_tool
def list_tenants_with_rating_tool(rating: str) -> List[str]:
    """List tenants whose credit rating matches *rating* (distractor).

    Args:
        rating: Credit-rating string such as ``"A"`` or ``"BBB"``.

    Returns:
        A list of tenant names.
    """

    return list_tenants_with_rating(rating)

# ---------------------------------------------------------------------------
# Public export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    list_property_categories_tool,
    get_property_category_id_tool,
    count_properties_by_category_id_tool,
    sum_integers_tool,
    # Distractors
    get_financial_summary_tool,
    list_tenants_with_rating_tool,
]
