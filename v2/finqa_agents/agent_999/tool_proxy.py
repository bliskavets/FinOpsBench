from __future__ import annotations

"""tool_proxy.py
Expose the *tools_augmented.py* helpers to the LLM in a format understood by
HuggingFace's *smolagents* package.  Each callable is wrapped with
`@smolagents.tools.tool`, which requires that every argument is documented in
Google-style *Args:* sections so that the library can derive an OpenAI-tool
JSON schema.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw business-logic functions (undecorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plans_approved_by_security_holders,
    get_outstanding_for_plan_year,
    get_remaining_for_plan_year,
    compute_percentage,
    get_weighted_average_exercise_price,
    list_metric_types,
    list_fiscal_years_for_plan,
)

###############################################################################
#                         Core, task-critical tools                           #
###############################################################################

@_make_tool
def list_plans_approved_by_security_holders_tool() -> List[str]:
    """Return all equity-compensation plans that were approved by security holders.

    Args:
        None

    Returns:
        List[str]: A list of plan names.
    """
    return list_plans_approved_by_security_holders()


@_make_tool
def get_outstanding_for_plan_year_tool(plan_name: str, fiscal_year: int) -> int:
    """Return the *outstanding* securities for a given plan/year.

    Args:
        plan_name (str): Exact name of the equity-compensation plan.
        fiscal_year (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int: Number of securities that would be issued upon exercise of outstanding awards.
    """
    return get_outstanding_for_plan_year(plan_name, fiscal_year)


@_make_tool
def get_remaining_for_plan_year_tool(plan_name: str, fiscal_year: int) -> int:
    """Return the *remaining* securities for a given plan/year.

    Args:
        plan_name (str): Exact name of the equity-compensation plan.
        fiscal_year (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int: Number of securities still available for future issuance.
    """
    return get_remaining_for_plan_year(plan_name, fiscal_year)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute *part / whole* as a percentage string.

    Args:
        part (int): Numerator.
        whole (int): Denominator – must be non-zero.
        decimals (int, optional): Number of decimal places to retain. Defaults to ``1``.

    Returns:
        str: Percentage including a trailing "%" sign.
    """
    return compute_percentage(part, whole, decimals)

###############################################################################
#                   Supplementary / distraction tools                         #
###############################################################################

@_make_tool
def get_weighted_average_exercise_price_tool(plan_name: str, fiscal_year: int) -> Optional[float]:
    """Return the weighted-average exercise price for *plan_name* in *fiscal_year*.

    Args:
        plan_name (str): Exact name of the equity-compensation plan.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float | None: Weighted-average exercise price, or ``None`` if unavailable.
    """
    return get_weighted_average_exercise_price(plan_name, fiscal_year)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return the distinct metric types stored in the database.

    Args:
        None

    Returns:
        List[str]: Metric-type strings such as ``"outstanding"`` and ``"remaining"``.
    """
    return list_metric_types()


@_make_tool
def list_fiscal_years_for_plan_tool(plan_name: str) -> List[int]:
    """Return every fiscal year for which *plan_name* has metric data.

    Args:
        plan_name (str): Exact name of the equity-compensation plan.

    Returns:
        List[int]: Sorted list of fiscal years available for the plan.
    """
    return list_fiscal_years_for_plan(plan_name)

# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_plans_approved_by_security_holders_tool,
    get_outstanding_for_plan_year_tool,
    get_remaining_for_plan_year_tool,
    compute_percentage_tool,
    get_weighted_average_exercise_price_tool,
    list_metric_types_tool,
    list_fiscal_years_for_plan_tool,
]
