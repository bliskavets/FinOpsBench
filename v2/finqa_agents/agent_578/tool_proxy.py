from __future__ import annotations

"""tool_proxy.py – thin wrappers around the helpers in tools_augmented.py
that are decorated with the `@_make_tool` helper from *smolagents*.

The only purpose of these wrappers is to attach JSON-schema metadata that
*smolagents* relies on when calling the tools.  For the metadata generation to
succeed, every argument appearing in the function signature **must** be
mentioned in the docstring.  The previous version was missing some parameter
explanations which broke the runtime import with the error:
    DocstringParsingException: ... no description for the argument 'name'

The docstrings below now follow the **Google-style** convention and explicitly
list all parameters and return types so that schema generation works.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Pull in the *real* business-logic helpers.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_repayment_schedules,
    get_schedule_id_by_name,
    get_repayment_amount_usd,
    convert_usd_to_thousands,
    calculate_change,
    # Decoys – included so that the exposed surface matches tools_augmented.ALL_TOOLS
    get_interest_rate_bps,
    get_capex_forecast_usd,
)

###############################################################################
# Primary tools
###############################################################################


@_make_tool
def list_all_repayment_schedules_tool() -> List[str]:
    """Return the textual names of every repayment schedule in the DB.

    Returns:
        List[str]: A sorted list of schedule names (e.g. ["principal_repayments"]).
    """

    return list_all_repayment_schedules()


@_make_tool
def get_schedule_id_by_name_tool(name: str) -> int:  # noqa: D401 – imperative name
    """Map a schedule *name* to its numeric identifier.

    Args:
        name (str): The textual schedule name (e.g. "principal_repayments").

    Returns:
        int: The auto-increment primary-key ID corresponding to the schedule.
    """

    return get_schedule_id_by_name(name)


@_make_tool
def get_repayment_amount_usd_tool(schedule_id: int, year: Union[int, str]) -> int:
    """Fetch the repayment amount (in raw USD) for a given year and schedule.

    Args:
        schedule_id (int): Numeric identifier obtained from
            `get_schedule_id_by_name_tool`.
        year (int | str): Fiscal year (e.g. 2006) or the literal string
            "thereafter".

    Returns:
        int: Repayment amount expressed in US dollars.
    """

    return get_repayment_amount_usd(schedule_id, year)


@_make_tool
def convert_usd_to_thousands_tool(amount_usd: int) -> int:
    """Convert a dollar amount to *thousands* of dollars using floor division.

    Args:
        amount_usd (int): Amount in US dollars.

    Returns:
        int: Equivalent amount in thousands of dollars.
    """

    return convert_usd_to_thousands(amount_usd)


@_make_tool
def calculate_change_tool(amount_earlier: int, amount_later: int) -> int:
    """Compute the difference *amount_earlier – amount_later*.

    Args:
        amount_earlier (int): The earlier period's value.
        amount_later (int):  The later period's value to subtract.

    Returns:
        int: The arithmetic difference.
    """

    return calculate_change(amount_earlier, amount_later)

###############################################################################
# Decoy tools – not needed to answer the question but kept for completeness
###############################################################################


@_make_tool
def get_interest_rate_bps_tool(year: Union[int, str]) -> int:
    """Retrieve the (irrelevant) interest rate for a given year.

    Args:
        year (int | str): Fiscal year to query.

    Returns:
        int: Interest rate expressed in basis points.
    """

    return get_interest_rate_bps(year)


@_make_tool
def get_capex_forecast_usd_tool(year: Union[int, str]) -> int:
    """Return the cap-ex forecast (USD) for a given year.  A distraction tool.

    Args:
        year (int | str): Fiscal year to query.

    Returns:
        int: Capital-expenditure forecast in US dollars.
    """

    return get_capex_forecast_usd(year)


# ---------------------------------------------------------------------------
# Registry consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_repayment_schedules_tool,
    get_schedule_id_by_name_tool,
    get_repayment_amount_usd_tool,
    convert_usd_to_thousands_tool,
    calculate_change_tool,
    # Decoys
    get_interest_rate_bps_tool,
    get_capex_forecast_usd_tool,
]
