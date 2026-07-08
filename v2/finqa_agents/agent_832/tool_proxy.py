from __future__ import annotations

"""Proxy module that exposes the augmented-finance helper functions as
smolagents-compatible tools.

The *agent_runner.py* script imports the variable ``TOOLS`` from this file and
feeds it to a *smolagents* ``ToolCallingAgent``.  Every element of ``TOOLS``
MUST therefore be a *smolagents* ``Tool`` object.  We obtain those objects by
wrapping the public helpers contained in ``tools_augmented.py`` with the
``@smolagents.tools.tool`` decorator (aliased locally as ``@_make_tool``).

A very common pitfall is that the decorator **parses the docstring** of the
wrapped function in order to build a JSON schema describing its interface.
Consequently, every argument has to be documented in the docstring; otherwise
smolagents will raise a ``DocstringParsingException``.  The original draft of
this file missed some of those descriptions, which is why the import failed in
*agent_runner.py*.  All docstrings have now been expanded to include explicit
``Args`` and ``Returns`` sections so that schema generation succeeds.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic functions imported from the augmented toolset               |
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_company_sector as _get_company_sector,
    get_baseline_investment as _get_baseline_investment,
    list_metric_names as _list_metric_names,
    get_years_available_for_company as _get_years_available_for_company,
    get_metric_value as _get_metric_value,
    calculate_percentage_return as _calculate_percentage_return,
    get_monthly_return as _get_monthly_return,
    get_dividend_yield as _get_dividend_yield,
)

###############################################################################
# Primary tools – genuinely required to answer the question                  #
###############################################################################

@_make_tool
def list_companies() -> List[str]:
    """Return the list of every company / index stored in the database.

    Args:
    Returns:
        List[str]: Company or index names sorted alphabetically.
    """
    return _list_companies()


@_make_tool
def get_company_sector(company: str) -> str:
    """Return the sector recorded for the specified *company*.

    Args:
        company (str): Exact name of the company / index as returned by
            :pyfunc:`list_companies`.

    Returns:
        str: The sector string stored in the database (e.g. "Healthcare").
    """
    return _get_company_sector(company)


@_make_tool
def get_baseline_investment() -> float:
    """Return the scenario's starting investment amount.

    The 10-K disclosure always assumes that **$100** was invested on the start
    date, so this helper reliably returns *100.0*.

    Args:
    Returns:
        float: The baseline investment value (100.0).
    """
    return _get_baseline_investment()


@_make_tool
def list_metric_names() -> List[str]:
    """Return every metric name present in the database.

    Examples include ``cumulative_value``, ``monthly_return`` and
    ``dividend_yield``.

    Args:
    Returns:
        List[str]: All metric names sorted alphabetically.
    """
    return _list_metric_names()


@_make_tool
def get_years_available_for_company(company: str, metric_name: str = "cumulative_value") -> List[int]:
    """Return the fiscal years that have *metric_name* data for *company*.

    Args:
        company (str): Exact company / index name.
        metric_name (str, optional): Name of the requested metric
            (defaults to ``"cumulative_value"``).

    Returns:
        List[int]: Sorted list of years that contain the requested data.
    """
    return _get_years_available_for_company(company, metric_name)


@_make_tool
def get_metric_value(company: str, year: int, metric_name: str) -> float:
    """Return the *metric_name* value for *company* in *year*.

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year (e.g. 2016).
        metric_name (str): Metric of interest (e.g. ``"cumulative_value"``).

    Returns:
        float: The numerical value stored in the database.
    """
    return _get_metric_value(company, year, metric_name)


@_make_tool
def calculate_percentage_return(initial_amount: float, final_amount: float) -> float:
    """Compute the percentage return between *initial_amount* and *final_amount*.

    The result is rounded to the nearest whole number, mimicking typical
    investor-relations rounding conventions.

    Args:
        initial_amount (float): Beginning-of-period value (e.g. 100.0).
        final_amount   (float): End-of-period value (e.g. 265.06).

    Returns:
        float: Percentage return (for example **165.0** for a 165 % gain).
    """
    return _calculate_percentage_return(initial_amount, final_amount)

###############################################################################
# Supplementary / decoy tools                                                #
###############################################################################

@_make_tool
def get_monthly_return(company: str, year: int) -> float:
    """Return a synthetic *monthly* return value for *company* in *year*.

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year.

    Returns:
        float: A contrived monthly return percentage (decoy information).
    """
    return _get_monthly_return(company, year)


@_make_tool
def get_dividend_yield(company: str, year: int) -> float:
    """Return the dividend yield for *company* in *year* (mostly decoy).

    Args:
        company (str): Exact company / index name.
        year (int): Fiscal year.

    Returns:
        float: Dividend yield percentage.
    """
    return _get_dividend_yield(company, year)

###############################################################################
# Public list consumed by *agent_runner.py*                                  #
###############################################################################

TOOLS = [
    list_companies,
    get_company_sector,
    get_baseline_investment,
    list_metric_names,
    get_years_available_for_company,
    get_metric_value,
    calculate_percentage_return,
    # Decoys
    get_monthly_return,
    get_dividend_yield,
]
