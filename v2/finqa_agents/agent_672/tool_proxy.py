from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the helper functions defined in ``tools_augmented``
as *smolagents*-compatible tools.  The ``agent_runner.py`` script simply does

    from tool_proxy import TOOLS

so we must provide a top-level list named ``TOOLS`` that contains *decorated*
callables (instances of `smolagents.tools.Tool`).  The `@_make_tool` decorator
converts an ordinary Python function into the JSON-schema object expected by
*smolagents*.

Every tool **must** have a docstring that lists *all* parameters under an
``Args:`` section (and preferably a ``Returns:`` section) otherwise
``smolagents`` will raise a ``DocstringParsingException``.  The initial version
was missing detailed *Args* blocks for several helpers which triggered the
runtime failure specified in the traceback.  This revised version adds
complete Google-style docstrings for **every** exported tool.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    get_company_id,
    list_company_benefit_plans,
    get_plan_id,
    get_matching_contribution_for_year,
    add_two_numbers,
    sum_list,
    get_total_contributions_all_plans,
    get_highest_matching_year,
)

###############################################################################
# Core tools – required to answer the benchmark question
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Look up a company by name and return its internal id.

    Args:
        company_name: Exact (but case-insensitive) company name as it appears
            in the database, e.g. ``"SL Green Realty Corp"``.

    Returns:
        The integer primary-key of the company in the *companies* table.
    """

    return get_company_id(company_name)


@_make_tool
def list_company_benefit_plans_tool(
    company_id: int,
    *,
    plan_type: Optional[str] = None,
) -> List[Tuple[int, str]]:
    """List the benefit plans a company sponsors.

    Args:
        company_id: Numeric id obtained via :pyfunc:`get_company_id_tool`.
        plan_type: Optional filter such as ``"401k"`` or ``"PENSION"``.  If
            *None*, all plans for the company are returned.

    Returns:
        A list of ``(plan_id, plan_name)`` tuples ordered by ``plan_id``.
    """

    return list_company_benefit_plans(company_id, plan_type)


@_make_tool
def get_plan_id_tool(company_name: str, plan_type: str) -> int:
    """Return the *id* of the first plan of *plan_type* for *company_name*.

    Args:
        company_name: The company’s exact legal name.
        plan_type: Plan category (e.g., ``"401k"`` or ``"PENSION"``).

    Returns:
        Integer primary-key of the matching plan in the *benefit_plans* table.
    """

    return get_plan_id(company_name, plan_type)


@_make_tool
def get_matching_contribution_for_year_tool(plan_id: int, year: int) -> int:
    """Fetch the 401(k) *matching* contribution for a specific year.

    Args:
        plan_id: Primary-key of the benefit plan (see
            :pyfunc:`get_plan_id_tool`).
        year: Four-digit fiscal year, e.g. ``2016``.

    Returns:
        Dollar amount of the matching contribution for *plan_id* in *year*.
    """

    return get_matching_contribution_for_year(plan_id, year)


@_make_tool
def add_two_numbers_tool(a: int, b: int) -> int:
    """Return the arithmetic sum of two integers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The value ``a + b``.
    """

    return add_two_numbers(a, b)


@_make_tool
def sum_list_tool(numbers: List[int]) -> int:
    """Sum a list of integers.

    Args:
        numbers: Sequence (list) of integers to be added together.

    Returns:
        Arithmetic sum of all values in *numbers*.
    """

    return sum_list(numbers)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution
###############################################################################


@_make_tool
def get_total_contributions_all_plans_tool(company_id: int, year: int) -> int:
    """Aggregate *all* contribution types across every plan for a company.

    Args:
        company_id: Primary-key of the company (see
            :pyfunc:`get_company_id_tool`).
        year: Four-digit fiscal year to aggregate, e.g. ``2017``.

    Returns:
        Combined dollar amount of **all** contributions made by the company in
        *year* across every benefit plan.
    """

    return get_total_contributions_all_plans(company_id, year)


@_make_tool
def get_highest_matching_year_tool(company_name: str) -> Tuple[int, int]:
    """Identify the year with the largest 401(k) matching contribution.

    Args:
        company_name: Exact name of the company.

    Returns:
        A tuple ``(year, amount)`` representing the fiscal year with the
        highest matching contribution and the corresponding dollar figure.
    """

    return get_highest_matching_year(company_name)

###############################################################################
# Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    get_company_id_tool,
    list_company_benefit_plans_tool,
    get_plan_id_tool,
    get_matching_contribution_for_year_tool,
    add_two_numbers_tool,
    sum_list_tool,
    get_total_contributions_all_plans_tool,
    get_highest_matching_year_tool,
]
