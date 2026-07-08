from __future__ import annotations

"""tool_proxy.py
===================
This module *adapts* the low-level helper functions defined in
`tools_augmented.py` so that they can be invoked by a *smolagents*
`ToolCallingAgent`.

Each wrapper function:
• Is decorated with `@_make_tool`, which lets *smolagents* expose it to the
  language-model.
• Contains a clear doc-string with an "Args:" section so that *smolagents*
  can auto-generate the JSON schema for tool-calls.
• Performs only thin delegation to the underlying helper – no extra logic –
  keeping behaviour identical to the source function.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_report_id,
    list_cost_types_for_report,
    get_unrecognized_cost,
    get_recognition_period,
    normalise_amount_to_billions,
    compute_annualised_cost,
    aggregate_unrecognized_cost_by_year,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def get_report_id_tool(report_date: str) -> Optional[int]:
    """Return the *internal* numeric identifier for a given report date.

    Args:
        report_date: Calendar date in the format ``YYYY-MM-DD``.

    Returns:
        The report's integer ID, or ``None`` if the date is absent from the DB.
    """
    return get_report_id(report_date)


@_make_tool
def list_cost_types_for_report_tool(report_date: str) -> List[str]:
    """List every compensation-cost *category* that appears in a report.

    Args:
        report_date: Date in ``YYYY-MM-DD`` form (e.g. ``"2009-12-31"``).

    Returns:
        Alphabetically-sorted list of cost-type names.
    """
    return list_cost_types_for_report(report_date)


@_make_tool
def get_unrecognized_cost_tool(report_date: str, cost_type: str) -> Dict[str, str]:
    """Retrieve the raw unrecognized cost for a (date, category) pair.

    Args:
        report_date: Report date ``YYYY-MM-DD``.
        cost_type:   Exact cost-type name (e.g. ``"unvested_stock_awards"``).

    Returns:
        ``{"amount": float, "unit": str}`` if found; otherwise an empty dict.
    """
    payload = get_unrecognized_cost(report_date, cost_type)
    return {} if payload is None else payload


@_make_tool
def get_recognition_period_tool(report_date: str, cost_type: str) -> float:
    """Return the weighted-average recognition period (years).

    Args:
        report_date: Report date ``YYYY-MM-DD``.
        cost_type:   Cost-type name.

    Returns:
        Number of years.  ``0.0`` signals that the pair was not found.
    """
    period = get_recognition_period(report_date, cost_type)
    return 0.0 if period is None else period


@_make_tool
def normalise_amount_to_billions_tool(amount: float, unit: str) -> float:
    """Convert *amount* expressed in ``unit`` to **billions** of USD.

    Args:
        amount: Monetary value.
        unit:   ``"million"`` or ``"billion"`` (case-insensitive).

    Returns:
        Same value expressed in billions.
    """
    return normalise_amount_to_billions(amount, unit)


@_make_tool
def compute_annualised_cost_tool(total_cost_billion: float, recognition_period_years: float) -> float:
    """Spread a total cost evenly across its recognition period.

    Args:
        total_cost_billion: Total unrecognized cost (billions).
        recognition_period_years: Number of years over which the cost will be recognised.

    Returns:
        Annual anticipated cost (billions per annum).
    """
    return compute_annualised_cost(total_cost_billion, recognition_period_years)


@_make_tool
def aggregate_unrecognized_cost_by_year_tool(fiscal_year: int, cost_type: str) -> float:
    """Aggregate unrecognized costs for an entire fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. ``2009``).
        cost_type:   Cost-type name.

    Returns:
        Sum of all unrecognized costs (in billions) for that year & category.
    """
    return aggregate_unrecognized_cost_by_year(fiscal_year, cost_type)


###############################################################################
#                              TOOL REGISTRY                                  #
###############################################################################

# The agent_runner.py script expects a top-level variable named ``TOOLS`` that
# is an *ordered* list of the callable tool objects.
TOOLS = [
    get_report_id_tool,
    list_cost_types_for_report_tool,
    get_unrecognized_cost_tool,
    get_recognition_period_tool,
    normalise_amount_to_billions_tool,
    compute_annualised_cost_tool,
    aggregate_unrecognized_cost_by_year_tool,
]
