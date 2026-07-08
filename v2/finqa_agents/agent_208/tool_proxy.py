from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions contained in *tools_augmented.py*
through wrapper functions decorated with ``@_make_tool`` so that they can be
consumed by HuggingFace's *smolagents* library.  The wrappers simply forward
to the real implementation while ensuring that every argument is serialisable
and—crucially—that **all parameters are documented in the docstring** (a
requirement for *smolagents* to auto-generate the JSON schema).
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

import tools_augmented as _t  # Underlying primitive helpers

###############################################################################
# Primary tool wrappers – one-to-one with tools_augmented.TOOLS
###############################################################################


@_make_tool
def list_available_schedules_tool() -> List[str]:
    """Return every schedule name present in the synthetic database.

    Returns:
        List[str]: Lexicographically-sorted list of schedule names.
    """

    return _t.list_available_schedules()


@_make_tool
def get_schedule_id_tool(schedule_name: str) -> Optional[int]:
    """Resolve *schedule_name* into its primary-key identifier.

    Args:
        schedule_name (str): Exact schedule name, e.g. ``"expected_benefit_payments"``.
    Returns:
        Optional[int]: Integer primary key if the schedule exists, otherwise ``None``.
    """

    return _t.get_schedule_id(schedule_name)


@_make_tool
def get_year_range_tool(start_year: int, end_year: int) -> List[int]:
    """Generate an inclusive list of consecutive years.

    Args:
        start_year (int): First year in the desired range (e.g. 2007).
        end_year   (int): Last  year in the desired range (e.g. 2011).
    Returns:
        List[int]: [start_year, start_year+1, …, end_year].
    """

    return _t.get_year_range(start_year, end_year)


@_make_tool
def fetch_payments_tool(schedule_id: int, years: List[int]) -> List[List[int]]:  # noqa: D401
    """Fetch payment rows for *schedule_id* limited to *years*.

    Args:
        schedule_id (int): Primary-key ID of the schedule.
        years (List[int]): Calendar years for which amounts are requested.
    Returns:
        List[List[int]]: ``[[year, amount_thousands], …]`` rows in ascending year order.
    """

    rows = _t.fetch_payments(schedule_id, years)
    return [[yr, amt] for yr, amt in rows]


@_make_tool
def extract_amounts_tool(payments: List[List[int]]) -> List[int]:
    """Strip the *year* component from each ``[year, amount]`` pair.

    Args:
        payments (List[List[int]]): Output from ``fetch_payments_tool``.
    Returns:
        List[int]: Monetary amounts (thousands of USD) in the same order.
    """

    tuple_payments = [tuple(p) for p in payments]  # type: ignore[arg-type]
    return _t.extract_amounts(tuple_payments)


@_make_tool
def calculate_total_tool(amounts: List[int]) -> int:  # noqa: D401
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts (List[int]): List of integer amounts (thousands of USD).
    Returns:
        int: Sum of the list or 0 if the list is empty.
    """

    return _t.calculate_total(amounts)

###############################################################################
# Supplementary / distractor tool wrappers – included for completeness
###############################################################################


@_make_tool
def get_schedule_description_tool(schedule_name: str) -> Optional[str]:
    """Return the human-readable description of *schedule_name*.

    Args:
        schedule_name (str): Name of the schedule whose description is desired.
    Returns:
        Optional[str]: Description string if found, else ``None``.
    """

    return _t.get_schedule_description(schedule_name)


@_make_tool
def list_currency_rates_tool(year: int) -> Dict[str, float]:
    """Return the FX rates stored for *year* (purely distractor data).

    Args:
        year (int): Calendar year for which FX rates are requested.
    Returns:
        Dict[str, float]: Mapping ``{currency: rate}``.
    """

    return _t.list_currency_rates(year)

###############################################################################
# Public registry expected by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools
    list_available_schedules_tool,
    get_schedule_id_tool,
    get_year_range_tool,
    fetch_payments_tool,
    extract_amounts_tool,
    calculate_total_tool,
    # Supplementary tools
    get_schedule_description_tool,
    list_currency_rates_tool,
]
