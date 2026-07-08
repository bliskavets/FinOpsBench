from __future__ import annotations

"""tool_proxy.py – converts low-level helper functions into *smolagents* tools
-------------------------------------------------------------------------------
Each public function from ``tools_augmented.py`` is wrapped with the
``@smolagents.tools.tool`` decorator so that it becomes a *Tool* object that a
`ToolCallingAgent` can invoke.  The wrappers do **not** add any logic – they
only provide rich, well-formed docstrings (with every argument documented) so
that *smolagents* can auto-generate a correct JSON schema for each tool.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper imports (actual business logic lives here) ----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_year_labels,
    get_year_id,
    list_benefit_categories,
    get_category_id,
    list_categories_for_year,
    get_payment_amount_by_ids,
    list_espp_years,
    get_espp_sales,
)

###############################################################################
# 🛠️  Core, task-relevant wrappers                                            #
###############################################################################


@_make_tool
def list_year_labels_tool() -> List[str]:
    """Return every *year_label* present in the benefit tables.

    Returns:
        A list of year-label strings, e.g. ``["2005", "2006", "2007", ...]``.
    """

    return list_year_labels()


@_make_tool
def get_year_id_tool(year_label: str) -> int:
    """Translate a human-readable *year_label* into its internal ID.

    Args:
        year_label: Fiscal-year label such as ``"2007"`` or ``"2010-2014"``.

    Returns:
        Surrogate primary-key integer used by the database for *year_label*.
    """

    return get_year_id(year_label)


@_make_tool
def list_benefit_categories_tool() -> List[str]:
    """Return all benefit-category names stored in the database.

    Returns:
        A list of category names, e.g. ``["pension", "other_postretirement", ...]``.
    """

    return list_benefit_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a *category_name* into its internal ID.

    Args:
        category_name: Name of the benefit category (e.g. ``"pension"``).

    Returns:
        Surrogate primary-key integer for the supplied *category_name*.
    """

    return get_category_id(category_name)


@_make_tool
def list_categories_for_year_tool(year_label: str) -> List[str]:
    """List benefit categories that have recorded payments for *year_label*.

    Args:
        year_label: Fiscal-year label whose categories should be returned.

    Returns:
        A list of category names that have non-zero payment records for the
        specified year.
    """

    return list_categories_for_year(year_label)


@_make_tool
def get_payment_amount_by_ids_tool(year_id: int, category_id: int) -> int:
    """Return the payment amount for a (year_id, category_id) pair.

    Args:
        year_id: Integer ID obtained from ``get_year_id_tool``.
        category_id: Integer ID obtained from ``get_category_id_tool``.

    Returns:
        Integer amount (in USD millions) for the specified combination. If the
        tuple does not exist, 0 is returned.
    """

    return get_payment_amount_by_ids(year_id, category_id)

###############################################################################
# ❌  ESPP-related distraction wrappers                                       #
###############################################################################


@_make_tool
def list_espp_years_tool() -> List[int]:
    """Return calendar years for which ESPP-sales data exists.

    Returns:
        A list of integer years, e.g. ``[2000, 2001, ...]``.
    """

    return list_espp_years()


@_make_tool
def get_espp_sales_tool(year: int) -> Dict[str, Any]:
    """Return ESPP sales statistics for a given *year* (decoy tool).

    Args:
        year: Calendar year for which ESPP data should be retrieved.

    Returns:
        A dictionary with keys:
            ``shares_sold`` – int
            ``avg_discount_price`` – float
        If no record exists for *year*, an empty dict is returned.
    """

    return get_espp_sales(year)

###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    # Core tools ----------------------------------------------------------------
    list_year_labels_tool,
    get_year_id_tool,
    list_benefit_categories_tool,
    get_category_id_tool,
    list_categories_for_year_tool,
    get_payment_amount_by_ids_tool,
    # Distractors ----------------------------------------------------------------
    list_espp_years_tool,
    get_espp_sales_tool,
]