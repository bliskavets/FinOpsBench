from __future__ import annotations

"""tool_proxy.py

Every helper found in ``tools_augmented.py`` is wrapped as a *smolagents* tool
using the ``@_make_tool`` decorator.  The wrapping docstrings follow the
*Google* style that `smolagents` is able to parse automatically.  A global
``TOOLS`` list gathers all wrapped callables so that external drivers (for
instance ``agent_runner.py``) can simply do

    from tool_proxy import TOOLS

and obtain the tool objects that must be passed to the agent.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_intangible_categories as _list_all_intangible_categories,
    get_category_id as _get_category_id,
    list_fiscal_years_for_category as _list_fiscal_years_for_category,
    get_latest_fiscal_year_for_category as _get_latest_fiscal_year_for_category,
    get_weighted_average_useful_life_for_category_and_year as _get_life_for_cat_year,
    compute_average as _compute_average,
    # Decoy helpers – not needed for the optimal reasoning path but exposed on purpose
    get_full_lifecycle_for_category as _get_full_lifecycle_for_category,
    get_number_of_categories as _get_number_of_categories,
)

###############################################################################
# 1️⃣  Functional wrappers — each with Google-style docstrings                #
###############################################################################


@_make_tool
def list_all_intangible_categories_tool() -> List[str]:
    """Return all intangible-asset category names stored in the database.

    Returns:
        A list with the names of every category sorted alphabetically.
    """

    return _list_all_intangible_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401 – imperative mood fine
    """Translate a category name into its internal numeric identifier.

    Args:
        category_name: Exact (case-insensitive) name of the intangible-asset
            category.

    Returns:
        The primary-key value associated with *category_name* in the database.
    """

    return _get_category_id(category_name)


@_make_tool
def list_fiscal_years_for_category_tool(category_name: str) -> List[int]:
    """List all fiscal years that contain data for a given category.

    Args:
        category_name: Intangible-asset category whose fiscal-year list is
            required.

    Returns:
        An ascending list of the fiscal years with available data.
    """

    return _list_fiscal_years_for_category(category_name)


@_make_tool
def get_latest_fiscal_year_for_category_tool(category_name: str) -> int:
    """Return the most recent fiscal year with data for *category_name*.

    Args:
        category_name: Intangible-asset category for which the latest year is
            requested.

    Returns:
        The latest fiscal year present in the database for *category_name*.
    """

    return _get_latest_fiscal_year_for_category(category_name)


@_make_tool
def get_weighted_average_useful_life_for_category_and_year_tool(
    category_name: str, fiscal_year: int
) -> float:
    """Fetch the weighted-average useful life (in years) for the inputs.

    Args:
        category_name: Intangible-asset category name.
        fiscal_year: Fiscal year for which the metric is requested.

    Returns:
        Weighted-average useful life expressed in years.
    """

    return _get_life_for_cat_year(category_name, fiscal_year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:  # noqa: D401 – acceptable
    """Compute the arithmetic mean of the provided numeric values.

    Args:
        values: A non-empty list containing numeric values.

    Returns:
        The arithmetic average of *values*.
    """

    return _compute_average(values)

# ---------------------------------------------------------------------------
# Decoy / distraction tools (not required by the optimal reasoning path)     
# ---------------------------------------------------------------------------


@_make_tool
def get_full_lifecycle_for_category_tool(category_name: str) -> List[Tuple[int, float]]:
    """Return every ``(fiscal_year, useful_life)`` pair for a category.

    Args:
        category_name: Intangible-asset category whose full historical record
            is requested.

    Returns:
        A list of tuples ``(fiscal_year, weighted_average_useful_life)`` sorted
        by fiscal year.
    """

    return _get_full_lifecycle_for_category(category_name)


@_make_tool
def get_number_of_categories_tool() -> int:
    """Return how many distinct intangible-asset categories exist in the DB.

    Returns:
        The number of unique categories stored in the database.
    """

    return _get_number_of_categories()

###############################################################################
# 2️⃣  Aggregate wrapped callables – this is what ``agent_runner.py`` imports #
###############################################################################

TOOLS = [
    list_all_intangible_categories_tool,
    get_category_id_tool,
    list_fiscal_years_for_category_tool,
    get_latest_fiscal_year_for_category_tool,
    get_weighted_average_useful_life_for_category_and_year_tool,
    compute_average_tool,
    # Decoys
    get_full_lifecycle_for_category_tool,
    get_number_of_categories_tool,
]
