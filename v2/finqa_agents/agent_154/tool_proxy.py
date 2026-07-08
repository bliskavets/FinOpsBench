from __future__ import annotations

"""Proxy layer that exposes the domain-specific helpers contained in
``tools_augmented.py`` as *smolagents-compatible* tools.

The agent_runner.py script simply imports ``TOOLS`` from this module and
feeds the list to ``smolagents.ToolCallingAgent``.  Therefore we:

1. Import every raw Python function we want the LLM to be able to call.
2. Wrap each one with the ``@_make_tool`` decorator provided by
   ``smolagents.tools`` so that runtime argument-validation JSON schemas are
   generated automatically.
3. Collect the decorated callables in the **exact** order we wish to expose
   them via the public ``TOOLS`` list.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    fetch_company_id,
    list_fiscal_years,
    fetch_year_id,
    fetch_option_pricing,
    compute_percent_change,
    list_annotations,
    compute_company_average,
)

################################################################################
# Core tools – directly required to solve the target question
################################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name stored in the database.

    Returns:
        List[str]: Alphabetically sorted company names.
    """

    return list_companies()


@_make_tool
def fetch_company_id_tool(company_name: str) -> int:
    """Lookup the surrogate key for a company.

    Args:
        company_name: Exact company name (e.g. "Visa Inc.").

    Returns:
        int: Internal identifier used in the DB.
    """

    return fetch_company_id(company_name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List every fiscal year present in the dataset.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. [2014, 2015, 2016]).
    """

    return list_fiscal_years()


@_make_tool
def fetch_year_id_tool(fiscal_year: int) -> int:
    """Lookup the surrogate key for a fiscal year.

    Args:
        fiscal_year: Calendar year of interest (e.g. 2015).

    Returns:
        int: Internal identifier used in the DB.
    """

    return fetch_year_id(fiscal_year)


@_make_tool
def fetch_option_pricing_tool(company_id: int, year_id: int) -> float:
    """Retrieve the fair-value-per-option metric.

    Args:
        company_id: Internal company identifier (see ``fetch_company_id_tool``).
        year_id: Internal fiscal-year identifier (see ``fetch_year_id_tool``).

    Returns:
        float: Fair value per option granted (USD).
    """

    return fetch_option_pricing(company_id, year_id)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare.

    Returns:
        float: Percent change expressed as a raw float
               (e.g. 24.7 for 24.7 %).
    """

    return compute_percent_change(old_value, new_value)

################################################################################
# Supplementary / distraction tools – not required for the optimal plan
################################################################################


@_make_tool
def list_annotations_tool(company_name: str, fiscal_year: int) -> List[str]:
    """Return any textual annotations stored for a company and fiscal year.

    Args:
        company_name: Exact company name.
        fiscal_year: Fiscal year (e.g. 2016).

    Returns:
        List[str]: Zero or more annotation strings.
    """

    return list_annotations(company_name, fiscal_year)


@_make_tool
def compute_company_average_tool(company_name: str, start_year: int, end_year: int) -> float:
    """Average fair value per option over a span of fiscal years.

    Args:
        company_name: Target company name.
        start_year: Inclusive start of the range.
        end_year: Inclusive end of the range.

    Returns:
        float: The average fair value per option for the specified window.
    """

    return compute_company_average(company_name, start_year, end_year)

################################################################################
# Public list consumed by agent_runner.py
################################################################################

TOOLS = [
    list_companies_tool,
    fetch_company_id_tool,
    list_fiscal_years_tool,
    fetch_year_id_tool,
    fetch_option_pricing_tool,
    compute_percent_change_tool,
    list_annotations_tool,
    compute_company_average_tool,
]
