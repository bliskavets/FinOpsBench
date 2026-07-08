from __future__ import annotations

"""tool_proxy.py
Expose the *smolagents*-compatible tool wrappers that the evaluation script
(agent_runner.py) will import.  Each wrapper is a very thin layer around the
primitive helpers defined in ``tools_augmented.py`` – its sole purpose is to
attach the ``@_make_tool`` decorator **and** provide a fully-specified
Google-style docstring so that *smolagents* can auto-generate a JSON schema for
argument / return-value validation.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helper functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_divisions_for_company,
    get_division_staff_count,
    compute_sum,
    compute_percentage_change,
    get_misc_expenses,  # ← decoy (not needed for the optimal plan)
)

# ---------------------------------------------------------------------------
# Wrapper functions – **each** has a full docstring that enumerates parameters
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """List the names of all companies contained in the synthetic database.

    Returns:
        list[str]: Alphabetically sorted company names.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Exact company name, e.g. "Goldman Sachs".

    Returns:
        int: Primary-key value that uniquely identifies the company in the DB.
    """

    return get_company_id(company_name)


@_make_tool
def list_divisions_for_company_tool(company_id: int) -> List[Tuple[int, str]]:
    """Return all divisions that belong to a specific company.

    Args:
        company_id (int): The numeric ID obtained from ``get_company_id_tool``.

    Returns:
        list[tuple[int, str]]: Tuples of ``(division_id, division_name)``.
    """

    return list_divisions_for_company(company_id)


@_make_tool
def get_division_staff_count_tool(division_id: int, year: int) -> int:
    """Fetch the head-count for a single division in a given fiscal year.

    Args:
        division_id (int): Identifier of the division whose staff figure is required.
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        int: Number of employees at year-end for the specified division/year.
    """

    return get_division_staff_count(division_id, year)


@_make_tool
def compute_sum_tool(numbers: List[int]) -> int:
    """Compute the arithmetic sum of a sequence of integers.

    Args:
        numbers (list[int]): A list of integers to add together.

    Returns:
        int: The sum of *numbers*.
    """

    return compute_sum(numbers)


@_make_tool
def compute_percentage_change_tool(new_value: int, old_value: int, decimals: int = 1) -> str:
    """Calculate the percentage change between two values.

    Args:
        new_value (int): The later / current value.
        old_value (int): The earlier / baseline value.
        decimals (int, optional): Number of decimal places to round to. Defaults to ``1``.

    Returns:
        str: Formatted percentage string with a trailing '%', e.g. "1.5%".
    """

    return compute_percentage_change(new_value, old_value, decimals)


# ----------------------------  Decoy tool  ----------------------------------


@_make_tool
def get_misc_expenses_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Retrieve miscellaneous expense categories for a company and year.

    Note:
        This tool is **not needed** to solve the primary task; it is included
        solely so that the full underlying API surface is available to the
        agent (mirroring ``tools_augmented.py``).

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year of interest.

    Returns:
        list[tuple[str, float]]: Tuples of ``(category, amount_mn)`` ordered by category.
    """

    return get_misc_expenses(company_id, year)


# ---------------------------------------------------------------------------
# Public export – the runner imports this list directly.
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_divisions_for_company_tool,
    get_division_staff_count_tool,
    compute_sum_tool,
    compute_percentage_change_tool,
    # decoy
    get_misc_expenses_tool,
]
