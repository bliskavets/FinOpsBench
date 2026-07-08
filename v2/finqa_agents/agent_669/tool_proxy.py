from __future__ import annotations
"""tool_proxy.py – exposes the augmented-DB helper layer to *smolagents*
-------------------------------------------------------------------------
All Python callables that the LLM agent should be able to invoke are defined
here.  Each low-level helper from ``tools_augmented.py`` is wrapped with the
``@tool`` decorator coming from *smolagents* so that the library can
auto-generate the JSON-schema interface required for tool calling.

NOTE: *smolagents* validates that every argument appearing in a function
signature is documented inside the docstring.  The previous version of this
file omitted those descriptions, which caused a
``DocstringParsingException``.  The docstrings have been expanded to satisfy
that requirement (Google-style **Args** / **Returns** sections).
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_companies,
    get_company_id,
    list_available_metrics,
    get_metric_value,
    compute_percentage_change,
    # supplementary helpers – not strictly necessary but nice to have
    get_revenue_components,
    explain_component,
)

###############################################################################
# Core tools – directly useful for the evaluation task
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names that contain the supplied *keyword*.

    Args:
        keyword: Case-insensitive substring to search for within stored
            company names.  For example ``"Entergy"`` would match
            "Entergy Corporation".

    Returns:
        A list of company names that include the given keyword.  If no
        matching companies exist, the list is empty.
    """

    return search_companies(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Resolve the database primary-key for *company_name*.

    Args:
        company_name: The exact legal name of the company as stored in the
            ``company`` table (e.g. "Entergy Corporation").

    Returns:
        Integer primary-key corresponding to the company row.
    """

    return get_company_id(company_name)


@_make_tool
def list_available_metrics_tool(company_id: int) -> List[str]:
    """List all financial metrics recorded for a company.

    Args:
        company_id: Numeric primary-key obtained via ``get_company_id_tool``.

    Returns:
        An alphabetically sorted list of metric names such as "Net Revenue",
        "EBITDA", etc.
    """

    return list_available_metrics(company_id)


@_make_tool
def get_metric_value_tool(company_id: int, metric_name: str, year: int) -> float:
    """Fetch the value (USD-millions) of *metric_name* for a given fiscal year.

    Args:
        company_id: Numeric primary-key for the company.
        metric_name: Descriptive name of the metric to retrieve (e.g.
            "Net Revenue").
        year: Four-digit fiscal year (e.g. 2017).

    Returns:
        The metric amount expressed in millions of U.S. dollars.
    """

    return get_metric_value(company_id, metric_name, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between *old_value* and *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: Comparison numeric value.

    Returns:
        The percentage change computed as ``((new_value − old_value) / old_value) × 100``.
    """

    return compute_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – exposed for completeness
###############################################################################


@_make_tool
def get_revenue_components_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return detailed revenue components for a company and year.

    Args:
        company_id: Numeric primary-key identifying the company of interest.
        year: Fiscal year whose component breakdown is requested.

    Returns:
        A list of ``(component_name, amount_in_millions)`` tuples.  These data
        are *not* required to answer the headline question but are provided
        for exploratory analysis.
    """

    return get_revenue_components(company_id, year)


@_make_tool
def explain_component_tool(component_name: str) -> str:
    """Provide a human-readable description for a revenue component.

    Args:
        component_name: Short label of the revenue component (case sensitive).

    Returns:
        Description text if available; otherwise a fallback string stating no
        description was found.
    """

    return explain_component(component_name)

###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    search_companies_tool,
    get_company_id_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    compute_percentage_change_tool,
    # supplementary
    get_revenue_components_tool,
    explain_component_tool,
]
