from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers implemented in ``tools_augmented.py`` as *smolagents* tools
that can be consumed by ``agent_runner.py``.

Each wrapper simply forwards its arguments to the real implementation but has
an explicit, **Google-style** docstring so that *smolagents* can auto-derive the
JSON schema it needs for function-calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_statement_types,
    list_financial_categories,
    list_synonyms_for_category,
    resolve_category_synonym,
    get_available_years_for_statement,
    get_amount_for_category_year,
    calculate_percentage_change,
)

################################################################################
# Wrapper functions (exposed to the LLM)
################################################################################


@_make_tool
def list_statement_types_tool() -> List[str]:
    """Return every distinct statement type stored in the database.

    Args:
    Returns:
        A list of statement-type strings such as ``cashflow`` or ``income``.
    """

    return list_statement_types()


@_make_tool
def list_financial_categories_tool() -> List[str]:
    """Return the canonical names of all available financial categories.

    Args:
    Returns:
        A list containing the canonical category names (case preserved).
    """

    return list_financial_categories()


@_make_tool
def list_synonyms_for_category_tool(category_name: str) -> List[str]:
    """List every registered synonym for *category_name*.

    Args:
        category_name: Canonical financial-category name (case-insensitive).

    Returns:
        A list of alternative spellings / abbreviations mapped to
        *category_name*.
    """

    return list_synonyms_for_category(category_name)


@_make_tool
def resolve_category_synonym_tool(alias: str) -> str:
    """Resolve an **alias** to its canonical financial-category name.

    Args:
        alias: A synonym, abbreviation, or even the canonical name itself
            (case-insensitive).

    Returns:
        The canonical financial-category name that *alias* maps to.
    """

    return resolve_category_synonym(alias)


@_make_tool
def get_available_years_for_statement_tool(statement_type: str) -> List[int]:
    """Return sorted list of fiscal years for which *statement_type* exists.

    Args:
        statement_type: Statement type such as ``cashflow`` or ``income``.

    Returns:
        A list of integer years (e.g., ``[2004, 2005, 2006]``).
    """

    return get_available_years_for_statement(statement_type)


@_make_tool
def get_amount_for_category_year_tool(
    category_name: str,
    year: int,
    statement_type: str = "cashflow",
) -> float:
    """Retrieve the numeric amount for *(category, year, statement_type)*.

    Args:
        category_name: Canonical financial-category name (e.g.,
            ``"cash provided by operating activities"``).
        year: Fiscal year of interest, e.g., ``2007``.
        statement_type: Statement type to query; defaults to ``"cashflow"``.

    Returns:
        The requested amount as a float.
    """

    return get_amount_for_category_year(category_name, year, statement_type)


@_make_tool
def calculate_percentage_change_tool(previous_amount: float, current_amount: float) -> float:
    """Compute percentage change between two amounts, rounded to one decimal.

    Args:
        previous_amount: The earlier period's numeric amount (denominator).
        current_amount: The later period's numeric amount (numerator).

    Returns:
        The percentage change ``((current − previous) / previous) × 100``
        rounded to one decimal place.  A positive value denotes growth.
    """

    return calculate_percentage_change(previous_amount, current_amount)


################################################################################
# List of all tools – imported by ``agent_runner.py``
################################################################################

TOOLS = [
    list_statement_types_tool,
    list_financial_categories_tool,
    list_synonyms_for_category_tool,
    resolve_category_synonym_tool,
    get_available_years_for_statement_tool,
    get_amount_for_category_year_tool,
    calculate_percentage_change_tool,
]
