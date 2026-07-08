from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A very thin wrapper that exposes the helper functions found in
``tools_augmented.py`` to *smolagents* via the ``@tool`` decorator.
The agent_runner.py script simply imports ``TOOLS`` from this file and feeds
it to a ``ToolCallingAgent`` – therefore **every** function we place in that
list must already be decorated.

Only a subset of the helpers in *tools_augmented.py* are needed for the target
question, but for completeness (and to mirror the agent in *agent.py*) we
surface all of the following public helpers:
    • list_companies
    • get_company_id
    • list_metrics_for_company
    • get_metric_id
    • list_years_for_metric
    • get_yearly_amount
    • calculate_difference
    • peek_random_financial_fact

Each wrapper below simply forwards the call to its underlying helper.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helper functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metrics_for_company,
    get_metric_id,
    list_years_for_metric,
    get_yearly_amount,
    calculate_difference,
    peek_random_financial_fact,
)

################################################################################
#                               TOOL  WRAPPERS                                 #
################################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of company names stored in the DB.

    Returns:
        A list where each element is the exact company name as recorded in the
        ``companies`` table.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a *company name* into its internal numeric identifier.

    Args:
        company_name: Exact, case-sensitive company name returned by
            ``list_companies_tool``.

    Returns:
        The integer ``company_id`` that the database uses for *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def list_metrics_for_company_tool(company_id: int) -> List[str]:
    """List distinct financial metrics recorded for a given company.

    Args:
        company_id: Numeric ID obtained via ``get_company_id_tool``.

    Returns:
        A list of metric names (e.g., "net revenue", "EBITDA") sorted
        alphabetically.
    """

    return list_metrics_for_company(company_id)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a human-readable *metric name* to its numeric ID.

    Args:
        metric_name: Financial metric name as stored in the DB.

    Returns:
        Integer ``metric_id`` corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(company_id: int, metric_id: int) -> List[int]:
    """Return fiscal years that contain data for the specified company & metric.

    Args:
        company_id: ID of the company (see ``get_company_id_tool``).
        metric_id:  ID of the metric  (see ``get_metric_id_tool``).

    Returns:
        A list of years (ints) sorted in ascending order.
    """

    return list_years_for_metric(company_id, metric_id)


@_make_tool
def get_yearly_amount_tool(company_id: int, metric_id: int, year: int) -> float:
    """Retrieve the amount (in millions USD) for a specific company/metric/year.

    Args:
        company_id: Numeric company identifier.
        metric_id:  Numeric metric identifier.
        year:       Four-digit fiscal year (e.g., 2004).

    Returns:
        The monetary amount stored in the DB (millions of USD).
    """

    return get_yearly_amount(company_id, metric_id, year)


@_make_tool
def calculate_difference_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute *new_value − old_value*, rounded to a given number of decimals.

    Args:
        new_value: More recent value (e.g., 2004 figure).
        old_value: Reference / older value (e.g., 2003 figure).
        decimals:  Number of decimal places for rounding (default = 1).

    Returns:
        The difference, rounded to *decimals* decimal places.
    """

    return calculate_difference(new_value, old_value, decimals)


@_make_tool
def peek_random_financial_fact_tool() -> str:
    """Return a random (possibly irrelevant) financial fact from the database.

    Returns:
        A decorative string with a (company, metric, year, amount) tuple.
    """

    return peek_random_financial_fact()


# ---------------------------------------------------------------------------
#  COLLECT THE WRAPPED TOOLS IN THE ORDER WE WISH TO EXPOSE THEM              
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_metrics_for_company_tool,
    get_metric_id_tool,
    list_years_for_metric_tool,
    get_yearly_amount_tool,
    calculate_difference_tool,
    peek_random_financial_fact_tool,
]
