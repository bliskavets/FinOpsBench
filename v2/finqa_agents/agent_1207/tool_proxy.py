from __future__ import annotations

"""
tool_proxy.py
~~~~~~~~~~~~~
Expose the domain-specific helpers from ``tools_augmented`` as *smolagents*
compatible tools.  Each wrapper is decorated with ``@_make_tool`` so the
library can discover the function signature, docstring and return-type and
build the appropriate JSON schema.

⚠️  *Very important*: **smolagents insists that every argument appearing in the
function signature is documented in the docstring** (see the traceback we
received).  Therefore every wrapper below follows the exact pattern expected
by the library: a short description, an "Args" block describing **each**
parameter, and a "Returns" block.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers implemented in ``tools_augmented`` ----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_name,
    list_available_years_for_company,
    get_reporting_period_id,
    get_translation_adjustment_balance,
    divide_and_round,
    get_revenue,  # <- distraction utility
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def find_company_id_by_name_tool(name_snippet: str) -> int:
    """Resolve a companyʼs internal identifier using a fuzzy name search.

    Args:
        name_snippet: A substring of the company name (case-insensitive).  For
            example, passing ``"Devon 2019"`` will match the full legal entity
            "Devon 2019" and return its unique integer ID.

    Returns:
        The integer ``company_id`` corresponding to the *first* matching row in
        the ``companies`` table.
    """

    return find_company_id_by_name(name_snippet)


@_make_tool
def list_available_years_for_company_tool(company_id: int) -> List[int]:
    """List calendar years with translation-adjustment data for a company.

    Args:
        company_id: The internal ID obtained from
            ``find_company_id_by_name_tool``.

    Returns:
        A sorted list of integer years (e.g. ``[2004, 2005, 2006]``) for which
        cumulative translation-adjustment balances exist.
    """

    return list_available_years_for_company(company_id)


@_make_tool
def get_reporting_period_id_tool(year: int, period_label: str = "December 31") -> int:
    """Translate a *(year, period_label)* pair into an internal period ID.

    Args:
        year: The calendar year (e.g. ``2005``).
        period_label: Human-readable label of the period.  Default is
            ``"December 31"`` because the dataset only stores year-end values.

    Returns:
        The integer identifier (**period_id**) representing the requested
        reporting period.
    """

    return get_reporting_period_id(year, period_label)


@_make_tool
def get_translation_adjustment_balance_tool(company_id: int, period_id: int) -> float:
    """Fetch the cumulative translation-adjustment balance.

    Args:
        company_id: Internal company identifier from ``companies`` table.
        period_id: Internal reporting-period identifier from
            ``reporting_periods`` table.

    Returns:
        Balance expressed in *millions* of U.S. dollars.
    """

    return get_translation_adjustment_balance(company_id, period_id)


@_make_tool
def divide_and_round_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Divide two numbers and round the result.

    Args:
        numerator: Dividend (float).
        denominator: Divisor (float).  Must be non-zero.
        decimals: Number of decimal places to round the quotient to.  Default
            is ``1``.

    Returns:
        The rounded quotient as a float.
    """

    return divide_and_round(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Distraction utility – *not required for the optimal answer* ----------------
# ---------------------------------------------------------------------------


@_make_tool
def get_revenue_tool(company_id: int, period_id: int) -> float:
    """Return a companyʼs total revenue for a given period (irrelevant).

    Args:
        company_id: Internal identifier of the company.
        period_id: Internal identifier of the reporting period.

    Returns:
        Revenue in millions of U.S. dollars.
    """

    return get_revenue(company_id, period_id)


###############################################################################
#                               Public export                                 #
###############################################################################

TOOLS = [
    find_company_id_by_name_tool,
    list_available_years_for_company_tool,
    get_reporting_period_id_tool,
    get_translation_adjustment_balance_tool,
    divide_and_round_tool,
    get_revenue_tool,  # keep the distractor in the toolbox
]
