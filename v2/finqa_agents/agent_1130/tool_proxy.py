from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the underlying helpers present in *tools_augmented.py* as smolagents
compatible tools so that *agent_runner.py* can import and use them.

Each wrapper is decorated with ``@_make_tool`` (re-exported from
``smolagents.tools``) which turns a normal Python function into a *Tool*
object understood by the *smolagents* runtime.

The *business logic* lives entirely in ``tools_augmented.py`` – this file is
just a thin adapter layer.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_parameters,
    get_company_id,
    get_param_id,
    get_available_years,
    fetch_param_value,
    calculate_percentage_change,
    fetch_estimated_risk_free_rate,  # decoy – intentionally exposed
)

###############################################################################
# Core wrappers (Google-style docstrings so smolagents can auto-generate JSON)
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company stored in the synthetic database.

    Returns:
        list[str]: Alphabetically sorted company names (e.g. ["Discover", "Mastercard", ...]).
    """

    return list_companies()


@_make_tool
def list_parameters_tool() -> List[str]:
    """Return every option-assumption parameter stored in the database.

    Returns:
        list[str]: Alphabetically sorted parameter names (e.g. ["risk_free_rate", "expected_volatility", ...]).
    """

    return list_parameters()


@_make_tool
def get_company_id_tool(name: str) -> Optional[int]:
    """Resolve *name* to the internal ``company_id`` surrogate key.

    Args:
        name: Exact company name (case-sensitive, e.g. "Mastercard").

    Returns:
        int | None: Numeric identifier if the company exists, otherwise ``None``.
    """

    return get_company_id(name)


@_make_tool
def get_param_id_tool(name: str) -> Optional[int]:
    """Resolve a parameter's textual name to its internal ``param_id`` key.

    Args:
        name: Parameter name (e.g. "risk_free_rate").

    Returns:
        int | None: Numeric identifier if present, else ``None``.
    """

    return get_param_id(name)


@_make_tool
def get_available_years_tool(company_id: int, param_id: int) -> List[int]:
    """List fiscal years for which a value exists for *(company_id, param_id)*.

    Args:
        company_id: Surrogate key obtained via ``get_company_id_tool``.
        param_id:   Surrogate key obtained via ``get_param_id_tool``.

    Returns:
        list[int]: Sorted list of years (e.g. [2007, 2008, 2009]).
    """

    return get_available_years(company_id, param_id)


@_make_tool
def fetch_param_value_tool(company_id: int, param_id: int, year: int) -> Optional[float]:
    """Fetch the numeric value for a specific *(company, parameter, year)* triple.

    Args:
        company_id: Surrogate key for the company.
        param_id:   Surrogate key for the parameter.
        year:       Fiscal year (e.g. 2009).

    Returns:
        float | None: Stored value or ``None`` if missing.
    """

    return fetch_param_value(company_id, param_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    The helper rounds to one decimal place and returns the *magnitude* of the
    decline/increase (positive values indicate a decrease when
    ``new_value < old_value``).

    Args:
        old_value: Initial numeric value.
        new_value: Value after the change.

    Returns:
        float: Percentage change rounded to one decimal (e.g. 21.9).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def fetch_estimated_risk_free_rate_tool(company_id: int, year: int) -> Optional[float]:
    """Return the **estimated** risk-free rate (decoy parameter).

    Args:
        company_id: Surrogate key for the company.
        year:       Fiscal year of interest.

    Returns:
        float | None: Estimated rate or ``None`` if unavailable.  Note that this
        value is *not* the official disclosed risk-free rate and therefore may
        differ from the one needed to answer the main question.
    """

    return fetch_estimated_risk_free_rate(company_id, year)


###############################################################################
# Public aggregation – imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    list_parameters_tool,
    get_company_id_tool,
    get_param_id_tool,
    get_available_years_tool,
    fetch_param_value_tool,
    calculate_percentage_change_tool,
    fetch_estimated_risk_free_rate_tool,  # distractor included for completeness
]