from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same helpers contained in ``tools_augmented.py`` but decorated
with ``@smolagents.tools.tool`` so that *smolagents* can discover and invoke
them.  The decorated callables are assembled into the public ``TOOLS`` list
consumed by ``agent_runner.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* (non-decorated) business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_compensation_plans as _list_available_compensation_plans,
    get_internal_plan_identifier as _get_internal_plan_identifier,
    get_fiscal_year_identifier as _get_fiscal_year_identifier,
    get_fiscal_quarter_identifier as _get_fiscal_quarter_identifier,
    fetch_units_granted as _fetch_units_granted,
    compute_integer_average as _compute_integer_average,
    get_all_years_with_quarterly_grants as _get_all_years_with_quarterly_grants,
    # Distractors
    get_shares_repurchased as _get_shares_repurchased,
    get_employee_purchase_volume as _get_employee_purchase_volume,
)

###############################################################################
#                            Core analytical tools                            #
###############################################################################


@_make_tool
def list_available_compensation_plans() -> List[str]:
    """Return every compensation-plan name stored in the internal database.

    Returns:
        List[str]: Alphabetically-sorted list of human-readable plan names.
    """

    return _list_available_compensation_plans()


@_make_tool
def get_internal_plan_identifier(plan_name: str) -> int:
    """Translate *plan_name* to its internal numeric id.

    Args:
        plan_name: Exact, human-readable name of a compensation plan (for
            example "Long-Term Incentive Plan").

    Returns:
        int: The unique ``plan_id`` associated with *plan_name*.
    """

    return _get_internal_plan_identifier(plan_name)


@_make_tool
def get_fiscal_year_identifier(year_number: int) -> int:
    """Convert a calendar year to the corresponding internal id.

    Args:
        year_number: Four-digit calendar year (e.g. ``2012``).

    Returns:
        int: Internal ``year_id`` tied to *year_number*.
    """

    return _get_fiscal_year_identifier(year_number)


@_make_tool
def get_fiscal_quarter_identifier(quarter_num: int) -> int:
    """Convert a fiscal-quarter number (1–4) to its internal id.

    Args:
        quarter_num: Fiscal quarter number between 1 and 4 inclusive.

    Returns:
        int: Internal ``quarter_id`` for the supplied quarter.
    """

    return _get_fiscal_quarter_identifier(quarter_num)


@_make_tool
def fetch_units_granted(plan_id: int, year_id: int, quarter_id: int) -> int:
    """Return how many units were granted for the given identifiers.

    Args:
        plan_id: Internal id of the compensation plan.
        year_id: Internal id of the fiscal year.
        quarter_id: Internal id of the fiscal quarter.

    Returns:
        int: Number of restricted stock units granted.
    """

    return _fetch_units_granted(plan_id, year_id, quarter_id)


@_make_tool
def compute_integer_average(values: List[int]) -> int:
    """Compute the arithmetic mean of *values* and round to the nearest int.

    Args:
        values: List of integer values to average.

    Returns:
        int: Rounded arithmetic mean of the supplied values.
    """

    return _compute_integer_average(values)

###############################################################################
#                     Supplementary / distraction tools                       #
###############################################################################


@_make_tool
def get_all_years_with_quarterly_grants(plan_id: int, quarter_num: int) -> List[int]:
    """List every calendar year with a grant for *plan_id* in *quarter_num*.

    Args:
        plan_id: Internal plan identifier.
        quarter_num: Fiscal quarter number (1–4).

    Returns:
        List[int]: Sorted list of calendar years containing at least one
            matching grant record.
    """

    return _get_all_years_with_quarterly_grants(plan_id, quarter_num)


@_make_tool
def get_shares_repurchased(year_number: int) -> int:
    """Return the total number of shares repurchased during *year_number*.

    Args:
        year_number: Calendar year of interest.

    Returns:
        int: Company shares repurchased in the specified year.
    """

    return _get_shares_repurchased(year_number)


@_make_tool
def get_employee_purchase_volume(employee_id: int, year_number: int) -> int:
    """Return ESPP shares purchased by *employee_id* in *year_number*.

    Args:
        employee_id: Synthetic employee identifier.
        year_number: Calendar year.

    Returns:
        int: Number of shares the employee bought via the ESPP.
    """

    return _get_employee_purchase_volume(employee_id, year_number)

# ---------------------------------------------------------------------------
# Public registry consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_compensation_plans,
    get_internal_plan_identifier,
    get_fiscal_year_identifier,
    get_fiscal_quarter_identifier,
    fetch_units_granted,
    compute_integer_average,
    # Extras / distractors
    get_all_years_with_quarterly_grants,
    get_shares_repurchased,
    get_employee_purchase_volume,
]
