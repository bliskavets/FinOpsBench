from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every public function defined in *tools_augmented.py* as a smolagents
Tool so that `agent_runner.py` can import the list `TOOLS` and pass it to the
`ToolCallingAgent`.

Only thin wrappers are needed – the business logic lives in *tools_augmented.py*.
Each wrapper simply forwards its arguments to the underlying implementation and
adds a Google-style docstring so that *smolagents* can derive a JSON schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    calculate_average,
    convert_cents_to_dollars,
    find_plan_id_by_name,
    get_contribution_amount_cents,
    get_employee_salary_cents,
    list_contribution_years_for_plan,
    read_financial_note,
)

###############################################################################
# Core tools – actually useful for solving the task
###############################################################################


@_make_tool
def find_plan_id_by_name_tool(plan_name: str) -> int:
    """Return the numeric identifier of a retirement plan.

    Args:
        plan_name (str): Exact (case-insensitive) plan name.

    Returns:
        int: Unique identifier of the plan.
    """
    return int(find_plan_id_by_name(plan_name))


@_make_tool
def list_contribution_years_for_plan_tool(
    plan_id: int, contribution_type: str = "company_match"
) -> List[int]:
    """List fiscal years that have recorded contributions for the plan.

    Args:
        plan_id (int): ID returned by ``find_plan_id_by_name``.
        contribution_type (str, optional): Contribution subtype to filter on.
            Defaults to ``"company_match"``.

    Returns:
        List[int]: Sorted list of distinct fiscal years.
    """
    return list_contribution_years_for_plan(plan_id, contribution_type)


@_make_tool
def get_contribution_amount_cents_tool(
    plan_id: int, year: int, contribution_type: str = "company_match"
) -> int:
    """Fetch the contribution amount for a specific plan/year/type.

    Args:
        plan_id (int): Numeric identifier of the plan.
        year (int): Fiscal year.
        contribution_type (str, optional): Contribution subtype. Defaults to
            ``"company_match"``.

    Returns:
        int: Amount expressed in *cents*.
    """
    return int(get_contribution_amount_cents(plan_id, year, contribution_type))


@_make_tool
def convert_cents_to_dollars_tool(amount_cents: int) -> float:
    """Convert an amount from cents to dollars.

    Args:
        amount_cents (int): Monetary amount in cents.

    Returns:
        float: Same amount in dollars.
    """
    return convert_cents_to_dollars(amount_cents)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of supplied numbers.

    Args:
        numbers (List[float]): Values to average. Must be non-empty.

    Returns:
        float: Arithmetic mean.
    """
    return calculate_average(numbers)

###############################################################################
# Distractor / auxiliary tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_employee_salary_cents_tool(employee_id: int, year: int) -> int:
    """Return salary information for an employee (irrelevant to main task).

    Args:
        employee_id (int): Unique employee identifier.
        year (int): Fiscal year of interest.

    Returns:
        int: Salary expressed in cents.
    """
    return int(get_employee_salary_cents(employee_id, year))


@_make_tool
def read_financial_note_tool(year: int) -> str:
    """Retrieve the narrative financial note for a given fiscal year.

    Args:
        year (int): Fiscal year.

    Returns:
        str: Narrative note text.
    """
    return read_financial_note(year)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    find_plan_id_by_name_tool,
    list_contribution_years_for_plan_tool,
    get_contribution_amount_cents_tool,
    convert_cents_to_dollars_tool,
    calculate_average_tool,
    # Distractors – still exposed to mimic the original toolset
    get_employee_salary_cents_tool,
    read_financial_note_tool,
]
