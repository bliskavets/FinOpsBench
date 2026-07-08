from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose a list of *smolagents*-compatible tools that wrap the helper functions
implemented in ``tools_augmented.py``.  These wrappers **must** provide
complete, well-formatted docstrings so that *smolagents* can auto-generate the
JSON schemas required for function calling.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_company_id_by_name,
    fetch_baseline_net_revenue,
    fetch_revenue_adjustments,
    sum_amounts,
    compute_percentage_change,
    fetch_supplementary_metric,  # ⇢ purely a distractor
)

###############################################################################
# Core tools that an agent will actually need
###############################################################################


@_make_tool
def fetch_company_id_by_name_tool(name: str) -> Optional[int]:
    """Look up *name* inside the database and return the ``company_id``.

    Args:
        name (str): Full or partial (case-insensitive) company name – for
            example ``"Entergy Corporation"``.

    Returns:
        Optional[int]: The primary-key identifier for the matching company, or
        ``None`` if the name is not found.
    """

    return fetch_company_id_by_name(name)


@_make_tool
def fetch_baseline_net_revenue_tool(company_id: int, year: int) -> Optional[float]:
    """Fetch the *baseline* net-revenue figure for a given company and year.

    Args:
        company_id (int): Numeric identifier obtained from
            :pyfunc:`fetch_company_id_by_name_tool`.
        year (int): Fiscal year (e.g. ``2003``).

    Returns:
        Optional[float]: Net-revenue baseline expressed in *millions* of USD, or
        ``None`` if no data row exists.
    """

    return fetch_baseline_net_revenue(company_id, year)


@_make_tool
def fetch_revenue_adjustments_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return all labelled revenue-adjustment items for *company_id*/*year*.

    Args:
        company_id (int): Target company identifier.
        year (int): Fiscal year whose adjustment entries should be returned.

    Returns:
        List[Tuple[str, float]]: A list where each element is ``(label, amount)``
        and *amount* is expressed in millions of USD.  The list can be empty
        when no adjustments exist for the supplied parameters.
    """

    return fetch_revenue_adjustments(company_id, year)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of numeric *amounts*.

    Args:
        amounts (List[float]): A list of numbers (positive, negative, or zero)
            expressed in millions of USD.

    Returns:
        float: The sum of the provided values.  If *amounts* is empty, the
        function returns ``0.0``.
    """

    return sum_amounts(amounts)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute and format the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): The baseline value that serves as the denominator.
        new_value (float): The comparative value that serves as the numerator.
        precision (int, optional): Number of decimal places to include in the
            formatted percentage string.  Defaults to ``1``.

    Returns:
        str: The computed change formatted as a percentage string – for
        example ``"0.1%"`` or ``"-2.7%"``.
    """

    return compute_percentage_change(old_value, new_value, precision)

###############################################################################
# Supplemental / noise tool – not needed for the optimal reasoning path
###############################################################################


@_make_tool
def fetch_supplementary_metric_tool(company_id: int, year: int, metric_name: str) -> Optional[float]:
    """Retrieve a supplementary (and likely irrelevant) financial metric.

    Args:
        company_id (int): Company identifier.
        year (int): Fiscal year.
        metric_name (str): Name of the metric to fetch, e.g. ``"EBITDA"`` or
            ``"Total assets"``.

    Returns:
        Optional[float]: Metric value if present; otherwise ``None``.
    """

    return fetch_supplementary_metric(company_id, year, metric_name)


###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    fetch_company_id_by_name_tool,
    fetch_baseline_net_revenue_tool,
    fetch_revenue_adjustments_tool,
    sum_amounts_tool,
    compute_percentage_change_tool,
    fetch_supplementary_metric_tool,  # keep signature parity with agent.py
]
