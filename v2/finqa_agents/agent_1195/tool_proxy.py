from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
as *smolagents* tools.  Each wrapper is decorated with
`@smolagents.tools.tool` so that the library can auto-generate the JSON
schemas needed for function-calling chat models.

IMPORTANT:  The *smolagents* library is strict about docstrings – every
parameter **must** be documented.  If an argument listed in the type hints is
missing from the docstring, `smolagents` raises a
`DocstringParsingException`.  Therefore, every tool below follows the Google
style docstring convention and explicitly documents **all** parameters and
return values.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (imported from our augmented environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_loc_categories,
    get_years_for_category,
    get_loc_secured_percentage,
    calculate_average,
    # ---------------- Distractors ------------------------------------------
    get_commitment_types,
    get_commitment_amount,
)

###############################################################################
# Core tools – directly required to answer the question                       #
###############################################################################


@_make_tool
def list_loc_categories_tool() -> List[str]:
    """Return all Letter-of-Credit (LOC) category names present in the DB.

    Args:
    Returns:
        List[str]: Alphabetically-sorted LOC category names, e.g.::
            ["commercial", "revolving", "standby"]
    """

    return list_loc_categories()


@_make_tool
def get_years_for_category_tool(category_name: str, ascending: bool = False) -> List[int]:
    """Return fiscal years for which *category_name* has security data.

    Args:
        category_name: Exact LOC category name (case-insensitive),
            e.g. "standby".
        ascending: If *True* the years are returned oldest → newest; if
            *False* (default) newest → oldest.

    Returns:
        List[int]: The list of fiscal years meeting the criteria.
    """

    return get_years_for_category(category_name, ascending=ascending)


@_make_tool
def get_loc_secured_percentage_tool(category_name: str, year: int) -> int:
    """Fetch the percentage of a LOC *category* that was secured in *year*.

    Args:
        category_name: LOC category name (e.g. "standby").
        year: Fiscal year, such as 2008.

    Returns:
        int: Secured-percentage value, e.g. ``66`` for *66 %*.
    """

    return get_loc_secured_percentage(category_name, year)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A non-empty list of numeric values.

    Returns:
        float: The arithmetic mean of the supplied numbers.
    """

    return calculate_average(numbers)

###############################################################################
# Supplementary / distractor tools – not needed for the optimal solution      #
###############################################################################


@_make_tool
def get_commitment_types_tool() -> List[str]:
    """Return the different commitment types recorded in the database.

    Args:
    Returns:
        List[str]: Commitment type names (purely informative).
    """

    return get_commitment_types()


@_make_tool
def get_commitment_amount_tool(year: int, commitment_type_name: str) -> float:
    """Return the commitment amount (in USD *millions*) for a type & year.

    Args:
        year: Fiscal year for which to retrieve the amount (e.g. 2008).
        commitment_type_name: Exact commitment type label, e.g.
            "letters of credit".

    Returns:
        float: Dollar amount expressed in *millions* (e.g. 8951.0).
    """

    return get_commitment_amount(year, commitment_type_name)

# ---------------------------------------------------------------------------
# Aggregate tool objects – this list is imported by *agent_runner.py*.
# ---------------------------------------------------------------------------
TOOLS = [
    # Core tools
    list_loc_categories_tool,
    get_years_for_category_tool,
    get_loc_secured_percentage_tool,
    calculate_average_tool,
    # Distractors
    get_commitment_types_tool,
    get_commitment_amount_tool,
]
