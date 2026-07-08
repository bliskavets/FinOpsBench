from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *decorated* tool functions that a ``smolagents``
`ToolCallingAgent` can invoke.  The low-level logic lives in
``tools_augmented.py`` – here we merely wrap those functions with the
``@tool`` decorator and gather them into the *TOOLS* list consumed by
``agent_runner.py``.
"""

from typing import List, Dict, Any

from tools_augmented import (
    search_companies,
    list_financial_metrics,
    get_financial_metric,
    get_revenue_change_components,
    get_gross_revenue,
    get_random_peer_comparison,
)

# ---------------------------------------------------------------------------
# smolagents – the decorator that converts plain functions into Tool objects
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by evaluation env
    raise ImportError(
        "The 'smolagents' package is required to use these tools. "
        "Install it via `pip install smolagents`."
    ) from exc

###############################################################################
#                           ───  WRAPPED TOOLS  ───
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Search for company names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside company names.

    Returns:
        Alphabetically-sorted list of matching company names.
    """

    return search_companies(keyword)


@_make_tool
def list_financial_metrics_tool(company_name: str, year: int) -> List[str]:
    """List all financial statement metrics available for *company_name*/*year*.

    Args:
        company_name: Exact legal name of the company (as stored in the DB).
        year: Fiscal year of interest (e.g. 2008).

    Returns:
        List of metric identifiers like ``net_revenue`` or ``ebitda``.
    """

    return list_financial_metrics(company_name, year)


@_make_tool
def get_financial_metric_tool(company_name: str, year: int, metric_name: str) -> float:
    """Retrieve a single numeric financial metric (in millions USD).

    Args:
        company_name: Exact legal name of the company.
        year: Fiscal year.
        metric_name: One of the identifiers returned by
            ``list_financial_metrics_tool`` (e.g. ``net_revenue``).

    Returns:
        The requested metric value expressed in *millions* of U.S. dollars.
    """

    return get_financial_metric(company_name, year, metric_name)


@_make_tool
def get_revenue_change_components_tool(
    company_name: str, base_year: int, target_year: int
) -> List[List[Any]]:
    """Return granular variance components between two years.

    Args:
        company_name: Exact legal name of the company.
        base_year: Earlier year (e.g. 2007).
        target_year: Later year (e.g. 2008).

    Returns:
        A list where each element is ``[component_description: str, amount: float]``.
        Amounts are signed (+/-) and expressed in *millions* USD.
    """

    # Convert tuple -> list for JSON-serialisation friendliness
    return [list(t) for t in get_revenue_change_components(company_name, base_year, target_year)]


# ------------------------------ Distractors ------------------------------ #


@_make_tool
def get_gross_revenue_tool(company_name: str, year: int) -> float:
    """Return *gross* revenue (likely not needed for the target question).

    Args:
        company_name: Exact legal name of the company.
        year: Fiscal year.

    Returns:
        Gross revenue amount in *millions* of U.S. dollars.
    """

    return get_gross_revenue(company_name, year)


@_make_tool
def get_random_peer_comparison_tool(company_name: str) -> Dict[str, float]:
    """Fetch a random peer-group net-revenue comparison (pure distraction).

    Args:
        company_name: Exact legal name of the reference company.

    Returns:
        Mapping ``{peer_company_name: net_revenue_in_millions}``.
    """

    return get_random_peer_comparison(company_name)


###############################################################################
#                           ───  TOOL REGISTRY  ───
###############################################################################

# The list imported by *agent_runner.py*
TOOLS = [
    search_companies_tool,
    list_financial_metrics_tool,
    get_financial_metric_tool,
    get_revenue_change_components_tool,
    get_gross_revenue_tool,
    get_random_peer_comparison_tool,
]
