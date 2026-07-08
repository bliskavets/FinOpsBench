from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin adapter layer that turns the helper functions inside
``tools_augmented.py`` into *smolagents* compatible tools.  Each public
function is wrapped with ``@_make_tool`` so that it can be invoked by a
``ToolCallingAgent``.  The wrappers themselves contain **no** additional
business logic – they simply forward the call after providing a docstring
that satisfies *smolagents*' docstring-parsing requirements.

The important part is the *TOOLS* list at the bottom: this is what
``agent_runner.py`` will import and pass to the agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Concrete implementations – imported from the synthetic toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_name,
    list_segments_for_company,
    get_segment_id_by_name,
    list_available_metrics,
    get_metric_id_by_name,
    get_financial_metric_value,
    calculate_percentage_change,
    # Optional / decoy helpers
    get_operating_income,
    get_gross_revenue,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list with **all** company names.

    Args:
    Returns:
        List[str]: A→Z sorted list containing every company name present in
        the synthetic dataset.
    """

    return list_companies()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Exact legal company name
            (e.g. "Entergy Corporation").

    Returns:
        int: ``company_id`` primary-key value that other tables reference.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def list_segments_for_company_tool(company_id: int) -> List[str]:
    """List all business-segment names for a given company.

    Args:
        company_id (int): Identifier obtained from
            ``get_company_id_by_name_tool``.

    Returns:
        List[str]: Segment names sorted alphabetically.
    """

    return list_segments_for_company(company_id)


@_make_tool
def get_segment_id_by_name_tool(company_id: int, segment_name: str) -> int:
    """Return the segment identifier for a company/segment pair.

    Args:
        company_id (int): Parent company identifier.
        segment_name (str): Exact segment label
            (e.g. "Wholesale Commodities").

    Returns:
        int: ``segment_id`` primary-key value.
    """

    return get_segment_id_by_name(company_id, segment_name)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every financial metric name stored in the database.

    Args:
    Returns:
        List[str]: Metric names such as "net_revenue", "gross_revenue", etc.
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Translate a metric name into its numeric identifier.

    Args:
        metric_name (str): Exact metric label (e.g. "net_revenue").

    Returns:
        int: ``metric_id`` primary-key value.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def get_financial_metric_value_tool(
    segment_id: int, metric_id: int, fiscal_year: int
) -> float:
    """Fetch a financial value for a metric/segment/year triplet.

    Args:
        segment_id (int): Segment identifier.
        metric_id (int): Metric identifier (e.g. from
            ``get_metric_id_by_name_tool``).
        fiscal_year (int): Four-digit fiscal year (e.g. ``2013``).

    Returns:
        float: Amount expressed in **millions of U.S. dollars**.
    """

    return get_financial_metric_value(segment_id, metric_id, fiscal_year)


@_make_tool
def calculate_percentage_change_tool(previous: float, current: float) -> float:
    """Compute the percentage change from *previous* to *current*.

    Args:
        previous (float): Earlier value – denominator of the calculation.
        current (float): Later value – numerator of the calculation.

    Returns:
        float: Percentage change rounded to **one decimal place**.
    """

    return calculate_percentage_change(previous, current)


# ---------------------------- Optional / decoy tools -------------------------


@_make_tool
def get_operating_income_tool(segment_id: int, fiscal_year: int) -> float:
    """Return *operating income* for the specified segment and year.

    A *decoy* utility – not required for the target question.

    Args:
        segment_id (int): Segment identifier.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float: Operating income (USD millions).
    """

    return get_operating_income(segment_id, fiscal_year)


@_make_tool
def get_gross_revenue_tool(segment_id: int, fiscal_year: int) -> float:
    """Return *gross revenue* for the specified segment and year.

    Another decoy tool that the agent **does not need** for the optimal plan.

    Args:
        segment_id (int): Segment identifier.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float: Gross revenue (USD millions).
    """

    return get_gross_revenue(segment_id, fiscal_year)

###############################################################################
#                               Public export                                 #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_by_name_tool,
    list_segments_for_company_tool,
    get_segment_id_by_name_tool,
    list_available_metrics_tool,
    get_metric_id_by_name_tool,
    get_financial_metric_value_tool,
    calculate_percentage_change_tool,
    # decoys
    get_operating_income_tool,
    get_gross_revenue_tool,
]