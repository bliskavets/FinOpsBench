from __future__ import annotations

"""tool_proxy.py – exposes the callable tools that the agent can use.

The *agent_runner.py* script expects to `import TOOLS` from this module.  Each
entry in ``TOOLS`` must be a Python callable decorated with
``@smolagents.tools.tool`` so that the *smolagents* runtime can generate the
JSON-schema that enables function-calling.

The actual business logic lives in *tools_augmented.py*.  Here we only provide
*thin wrappers* around those lower-level helpers so that we can attach the
required metadata and docstrings.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_category_id as _resolve_category_id,
    fetch_sensitivity_measure as _fetch_sensitivity_measure,
    compute_percentage as _compute_percentage,
    list_asset_categories as _list_asset_categories,
    list_available_measures as _list_available_measures,
    describe_category as _describe_category,
    get_macro_factors as _get_macro_factors,
)

# ---------------------------------------------------------------------------
# Public wrappers – each one gets the @_make_tool decorator so that the LLM
# can call it via the *smolagents* ToolCallingAgent interface.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_category_id_tool(name: str) -> int:  # noqa: D401
    """Return the numeric identifier for an asset category.

    Args:
        name: Human-readable category name (case-insensitive), e.g. "equity",
            "debt", or "total".

    Returns:
        The primary-key (`int`) corresponding to that category inside the SQL
        database.
    """

    return _resolve_category_id(name)


@_make_tool
def fetch_sensitivity_measure_tool(category_id: int, year: int, measure: str = "10pct") -> float:  # noqa: E501
    """Retrieve the sensitivity amount (in millions of USD).

    Args:
        category_id: Numeric identifier obtained via ``resolve_category_id_tool``.
        year: Calendar year to query, e.g. ``2013``.
        measure: Label of the risk measure (default is ``"10pct"``).

    Returns:
        The requested sensitivity amount expressed in **millions** of U.S.
        dollars.
    """

    return _fetch_sensitivity_measure(category_id, year, measure)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> str:  # noqa: D401
    """Compute ``part / whole`` and return a rounded percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must not be zero).

    Returns:
        Percentage rounded to the nearest integer and suffixed with a "%",
        e.g. ``"60%"``.
    """

    return _compute_percentage(part, whole)


# ----------------------- Supplementary / exploratory tools ------------------


@_make_tool
def list_asset_categories_tool() -> List[str]:  # noqa: D401
    """Return all asset-category names contained in the database.

    Args:
        None

    Returns:
        A list of category names in lower-case form.
    """

    return _list_asset_categories()


@_make_tool
def list_available_measures_tool(category_id: int) -> List[str]:  # noqa: D401
    """List distinct risk-measure labels for a specific category.

    Args:
        category_id: Numeric identifier of the asset category.

    Returns:
        A list of labels such as ``["10pct", "var"]``.
    """

    return _list_available_measures(category_id)


@_make_tool
def describe_category_tool(category_id: int) -> str:  # noqa: D401
    """Provide the textual description of an asset category.

    Args:
        category_id: Numeric identifier of the asset category.

    Returns:
        A free-text description stored in the DB, or an empty string if none
        exists.
    """

    return _describe_category(category_id)


@_make_tool
def get_macro_factors_tool(year: int) -> Dict[str, float]:  # noqa: D401
    """Retrieve macro-economic factors for the supplied year (decoy tool).

    Args:
        year: Calendar year, e.g. ``2013``.

    Returns:
        A dictionary containing keys ``gdp_growth``, ``inflation`` and
        ``unemployment``.
    """

    return _get_macro_factors(year)


# ---------------------------------------------------------------------------
# The list that *agent_runner.py* consumes
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_category_id_tool,
    fetch_sensitivity_measure_tool,
    compute_percentage_tool,
    list_asset_categories_tool,
    list_available_measures_tool,
    describe_category_tool,
    get_macro_factors_tool,
]
