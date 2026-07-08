from __future__ import annotations

"""tool_proxy.py
-----------------------------------------------------------------
Expose the helper functions defined in ``tools_augmented.py`` as
*smolagents* Tool objects.  The agent_runner script merely imports the
``TOOLS`` list from this module, so the only public symbol we export is
that list.

IMPORTANT – *smolagents* parses a tool's docstring to construct the JSON
schema it submits to the LLM.  Therefore **every argument must be
explicitly documented** under an ``Args:`` section and the return value
under ``Returns:``.  Omitting any of those fields will trigger a
``DocstringParsingException`` at import-time.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_month_id,
    get_month_name,
    get_quarter_of_month,
    get_monthly_shares_purchased_thousands,
    list_month_ids_in_quarter,
    get_quarter_total_shares_thousands,
    sum_monthly_shares_for_month_ids,
    calculate_percentage,
    list_all_repurchase_program_codes,
    get_repurchase_program_details,
)

# ---------------------------------------------------------------------------
# Core tools that are genuinely helpful for the December-2018 percentage task
# ---------------------------------------------------------------------------


@_make_tool
def get_month_id_tool(month_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID assigned to *month_name*.

    Args:
        month_name: English month name, e.g. "December" (case-insensitive).

    Returns:
        Integer primary-key of the month inside the ``months`` table.
    """

    return get_month_id(month_name)


@_make_tool
def get_month_name_tool(month_id: int) -> str:  # noqa: D401
    """Reverse lookup: convert *month_id* into its canonical month name.

    Args:
        month_id: Primary-key ID obtained from the ``months`` table.

    Returns:
        Canonical English month name, e.g. "December".
    """

    return get_month_name(month_id)


@_make_tool
def get_quarter_of_month_tool(month_name: str) -> int:  # noqa: D401
    """Determine the fiscal quarter (1-4) that a given month belongs to.

    Args:
        month_name: English month name such as "December".

    Returns:
        Fiscal quarter number (1, 2, 3 or 4).
    """

    return get_quarter_of_month(month_name)


@_make_tool
def get_monthly_shares_purchased_thousands_tool(month_name: str, year: int) -> int:  # noqa: D401,E501
    """Fetch the shares repurchased during a month in the specified year.

    Args:
        month_name: English month name (e.g. "December").
        year: Four-digit fiscal year (e.g. 2018).

    Returns:
        Shares repurchased in that period expressed **in thousands**.
    """

    return get_monthly_shares_purchased_thousands(month_name, year)


@_make_tool
def list_month_ids_in_quarter_tool(quarter: int) -> List[int]:  # noqa: D401
    """List all month IDs that constitute a particular quarter.

    Args:
        quarter: Quarter number (1-4).

    Returns:
        Ordered list of month IDs belonging to the specified quarter.
    """

    return list_month_ids_in_quarter(quarter)


@_make_tool
def get_quarter_total_shares_thousands_tool(year: int, quarter: int) -> int:  # noqa: D401,E501
    """Return total shares repurchased in *year* / Q*quarter*.

    Args:
        year: Fiscal year, e.g. 2018.
        quarter: Fiscal quarter (1-4).

    Returns:
        Aggregate shares (in thousands) repurchased during the quarter.
    """

    return get_quarter_total_shares_thousands(year, quarter)


@_make_tool
def sum_monthly_shares_for_month_ids_tool(year: int, month_ids: List[int]) -> int:  # noqa: D401,E501
    """Utility to sum monthly repurchase figures for an arbitrary set of months.

    Args:
        year: Fiscal year for which the sum should be computed.
        month_ids: List of primary-key IDs referencing the desired months.

    Returns:
        Sum of shares repurchased (in thousands) across the supplied months.
    """

    return sum_monthly_shares_for_month_ids(year, month_ids)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> float:  # noqa: D401,E501
    """Compute a percentage and round it to the requested precision.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        decimals: Number of decimal places to round to (default: 1).

    Returns:
        ``(part / whole) * 100`` rounded to *decimals* places.
    """

    return calculate_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def list_all_repurchase_program_codes_tool() -> List[str]:  # noqa: D401
    """Return all share-repurchase programme codes (mostly irrelevant).

    Args:
        None

    Returns:
        A list of programme code strings, e.g. ["PRG2018A", "PRG2019B"].
    """

    return list_all_repurchase_program_codes()


@_make_tool
def get_repurchase_program_details_tool(program_code: str) -> Tuple[str, str, int]:  # noqa: D401,E501
    """Retrieve meta-data for a given repurchase programme code.

    Args:
        program_code: Programme code obtained from
            ``list_all_repurchase_program_codes_tool``.

    Returns:
        Tuple ``(start_date, end_date, max_shares_millions)`` where:
            • start_date – ISO date string when the programme began.
            • end_date   – ISO date string when the programme ended.
            • max_shares_millions – Authorised limit in millions of shares.
    """

    return get_repurchase_program_details(program_code)


# ---------------------------------------------------------------------------
# Public constant imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_month_id_tool,
    get_month_name_tool,
    get_quarter_of_month_tool,
    get_monthly_shares_purchased_thousands_tool,
    list_month_ids_in_quarter_tool,
    get_quarter_total_shares_thousands_tool,
    sum_monthly_shares_for_month_ids_tool,
    calculate_percentage_tool,
    list_all_repurchase_program_codes_tool,
    get_repurchase_program_details_tool,
]
