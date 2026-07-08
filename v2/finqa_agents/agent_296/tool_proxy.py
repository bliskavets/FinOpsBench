from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
*smolagents* `Tool`s so that **agent_runner.py** can import and use them.

Each wrapper MUST have a well-formed, comprehensive docstring – the
`@_make_tool` decorator parses these docstrings to build an OpenAI-style JSON
schema.  In particular, every argument appearing in the function signature
needs a corresponding `Args:` entry; otherwise smolagents will raise a
`DocstringParsingException`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the domain-logic helpers (pure Python functions that query the SQLite
# database in read-only mode).  We simply *wrap* them so they become usable
# by the LLM agent.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names as _list_all_plan_names,
    list_all_aliases as _list_all_aliases,
    resolve_alias as _resolve_alias,
    list_available_fiscal_years as _list_available_fiscal_years,
    get_yearly_shares_kt as _get_yearly_shares_kt,
    sum_total_yearly_shares_kt as _sum_total_yearly_shares_kt,
    # optional / distractor helpers
    list_plans_by_category as _list_plans_by_category,
    get_cumulative_shares_kt as _get_cumulative_shares_kt,
)

###############################################################################
# Core tools – required for answering the target question
###############################################################################


@_make_tool
def list_all_plan_names() -> List[str]:
    """Return **all** canonical equity-compensation plan names.

    The names are sorted alphabetically for convenience.

    Args:
    Returns:
        List[str]: Alphabetically sorted canonical plan names present in the
            internal database.
    """

    return _list_all_plan_names()


@_make_tool
def list_all_aliases() -> List[str]:
    """Return every textual alias that maps to a plan.

    Aliases include:  
      • Alternate spellings / spacing variants (e.g. "Vertex 401 ( k ) Plan")  
      • Abbreviations (e.g. "ESPP")  
      • In some cases the canonical names themselves.

    Args:
    Returns:
        List[str]: All alias strings known to the system.
    """

    return _list_all_aliases()


@_make_tool
def resolve_alias(alias_or_name: str) -> Optional[str]:
    """Resolve *alias_or_name* to its canonical plan name.

    Args:
        alias_or_name (str): Either a canonical plan name **or** one of its
            textual aliases.  If it is already canonical, it is returned
            unchanged.

    Returns:
        Optional[str]: Canonical plan name if the input can be resolved;
        otherwise **None**.
    """

    return _resolve_alias(alias_or_name)


@_make_tool
def list_available_fiscal_years() -> List[int]:
    """Return the fiscal years for which any share data are available.

    Args:
    Returns:
        List[int]: Fiscal years sorted in ascending order.
    """

    return _list_available_fiscal_years()


@_make_tool
def get_yearly_shares_kt(plan_name: str, fiscal_year: int) -> int:
    """Return shares (in **thousands**) reserved for *plan_name* in *fiscal_year*.

    Args:
        plan_name (str): Canonical plan name **or** a resolvable alias.
        fiscal_year (int): Fiscal year of interest (e.g., ``2005``).

    Returns:
        int: Share count expressed in thousands of shares.
    """

    return _get_yearly_shares_kt(plan_name, fiscal_year)


@_make_tool
def sum_total_yearly_shares_kt(fiscal_year: int) -> int:
    """Return aggregate shares (in thousands) across **all** plans for a year.

    Args:
        fiscal_year (int): Fiscal year for which the total is requested.

    Returns:
        int: Total shares (in thousands) across every plan for *fiscal_year*.
    """

    return _sum_total_yearly_shares_kt(fiscal_year)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution
###############################################################################


@_make_tool
def list_plans_by_category(category_name: str) -> List[str]:
    """Return canonical plan names that belong to *category_name*.

    Primarily provided as a distraction; it is **not** required to answer the
    target 401(k) percentage question.

    Args:
        category_name (str): Exact category label (case-sensitive).

    Returns:
        List[str]: Canonical plan names in the specified category.
    """

    return _list_plans_by_category(category_name)


@_make_tool
def get_cumulative_shares_kt(plan_name: str) -> int:
    """Return cumulative shares across **all** years for *plan_name*.

    Args:
        plan_name (str): Canonical plan name **or** a resolvable alias.

    Returns:
        int: Sum of shares (in thousands) reserved for the plan across every
        fiscal year in the database.
    """

    return _get_cumulative_shares_kt(plan_name)

# ---------------------------------------------------------------------------
# The list imported by agent_runner.py – order can be arbitrary, but following
# the same order as the positive example for familiarity.
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_plan_names,
    list_all_aliases,
    resolve_alias,
    list_available_fiscal_years,
    get_yearly_shares_kt,
    sum_total_yearly_shares_kt,
    # optional helpers (distractors)
    list_plans_by_category,
    get_cumulative_shares_kt,
]
