from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the low-level helper functions in ``tools_augmented.py`` as
*smolagents* tools so they can be called by the LLM agent defined in
``agent_runner.py``.

Every wrapper must:
1. Be decorated with ``@_make_tool`` so that *smolagents* registers it.
2. Contain **type hints** – these are converted to a JSON schema for the
   function call interface.
3. Provide a docstring that includes *both* an ``Args`` section (with a line
   for **every** parameter) and a ``Returns`` section.  The smolagents parser
   is strict; omitting a parameter description will raise
   ``DocstringParsingException``.

The list named ``TOOLS`` at the bottom is what ``agent_runner.py`` imports.
"""

from typing import Dict, List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_category_ids,
    get_category_details,
    get_category_id_by_name,
    list_fiscal_years_for_category,
    get_capital_expenditure,
    calculate_percentage_decrease,
    list_projects,
    get_project_total_expenditures,
)

###############################################################################
#                               Core tools                                    #
###############################################################################


@_make_tool
def list_category_ids_tool(basis_type: Optional[str] = None) -> List[int]:
    """Return the IDs of all expenditure *categories*.

    Args:
        basis_type: Optional filter for the accounting basis – e.g. ``"GAAP"``
            or ``"Non-GAAP"``.  When ``None`` (default) no filtering is
            applied and *all* category IDs are returned.

    Returns:
        A list of integer ``category_id`` values.  The list can be empty if no
        category matches the filter.
    """
    return list_category_ids(basis_type)


@_make_tool
def get_category_details_tool(category_id: int) -> Dict[str, str]:
    """Fetch metadata for a single category.

    Args:
        category_id: The numeric identifier of the category of interest.

    Returns:
        A dictionary with two keys:
            • ``name``: Human-readable category name.
            • ``basis_type``: The accounting basis (e.g. ``"GAAP"``).
    """
    return get_category_details(category_id)


@_make_tool
def get_category_id_by_name_tool(name: str, basis_type: str) -> int:
    """Look up a category ID given its *name* and *basis type*.

    Args:
        name: Case-insensitive category name to search for (e.g.
            ``"Capital Expenditures"``).
        basis_type: Exact accounting-basis match required – typically
            ``"GAAP"`` or ``"Non-GAAP"``.

    Returns:
        The integer ``category_id`` corresponding to the provided *name* and
        *basis_type*.
    """
    return get_category_id_by_name(name, basis_type)


@_make_tool
def list_fiscal_years_for_category_tool(category_id: int) -> List[int]:
    """List fiscal years that contain data for *category_id*.

    Args:
        category_id: Identifier of the expenditure category.

    Returns:
        A sorted list of fiscal-year integers (e.g. ``[2014, 2015, 2016]``).
    """
    return list_fiscal_years_for_category(category_id)


@_make_tool
def get_capital_expenditure_tool(category_id: int, fiscal_year: int) -> float:
    """Retrieve a capital-expenditure amount.

    Args:
        category_id: Identifier of the expenditure category.
        fiscal_year: Fiscal year for which the amount is requested.

    Returns:
        The expenditure amount in **millions of USD**.
    """
    return get_capital_expenditure(category_id, fiscal_year)


@_make_tool
def calculate_percentage_decrease_tool(previous_value: float, current_value: float) -> float:
    """Compute the percentage decrease from *previous_value* to *current_value*.

    Args:
        previous_value: The earlier (baseline) numeric value.
        current_value:  The later numeric value to compare against the
            baseline.

    Returns:
        The percentage decrease, rounded to two decimal places (e.g. ``12.34``
        for a 12.34 % drop).
    """
    return calculate_percentage_decrease(previous_value, current_value)

###############################################################################
#                         Distractor / auxiliary tools                        #
###############################################################################


@_make_tool
def list_projects_tool() -> List[Tuple[int, str]]:
    """Return the list of projects stored in the database.

    Args:
        None

    Returns:
        A list of ``(project_id, project_name)`` tuples.  This information is
        *not* required to solve the primary task – it is included solely as a
        distractor.
    """
    return list_projects()


@_make_tool
def get_project_total_expenditures_tool(project_id: int) -> float:
    """Return total spending recorded for a specific project.

    Args:
        project_id: Identifier of the project whose cumulative expenditures
            should be summed.

    Returns:
        Total amount in millions of USD across all cost categories for the
        given project.
    """
    return get_project_total_expenditures(project_id)

###############################################################################
#                              Public registry                                #
###############################################################################

TOOLS = [
    # Core tools
    list_category_ids_tool,
    get_category_details_tool,
    get_category_id_by_name_tool,
    list_fiscal_years_for_category_tool,
    get_capital_expenditure_tool,
    calculate_percentage_decrease_tool,
    # Distractors
    list_projects_tool,
    get_project_total_expenditures_tool,
]
