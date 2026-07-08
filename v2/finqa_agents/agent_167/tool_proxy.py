from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes every public helper contained in
*tools_augmented.py* as a callable *smolagents* **tool**.

Each wrapper is annotated with ``@_make_tool`` so that the *smolagents*
framework can introspect the function signature **and** its doc-string to
produce a JSON schema that will be sent to the LLM.

IMPORTANT:  The *smolagents* parser expects every argument that shows up in the
function signature to also be documented in the doc-string.  Therefore all
wrappers below follow the Google-style *Args / Returns* convention.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers that do the real heavy lifting
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    search_companies,
    get_company_id,
    list_metric_codes,
    get_metric_code_by_name,
    list_years_for_company,
    get_report_id,
    get_metric_value,
    get_raw_metric_string,
    get_metric_unit,
)

###############################################################################
# Tool wrappers – kept intentionally *very* thin
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Search for company names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside each company name.

    Returns:
        A list of matching company names (may be empty).
    """

    return search_companies(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a **company name** into its internal numeric *company_id*.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        The corresponding ``company_id``.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_codes_tool() -> List[Tuple[str, str]]:
    """List all available financial metrics.

    Returns:
        A list of tuples ``(metric_code, metric_name)`` ordered alphabetically
        by the metric's human-readable name.
    """

    return list_metric_codes()


@_make_tool
def get_metric_code_by_name_tool(metric_name: str) -> str:
    """Return the *metric_code* that exactly matches *metric_name*.

    Args:
        metric_name: Human-readable metric name, **case-sensitive**.

    Returns:
        The corresponding short metric code (e.g. ``"IA"``).
    """

    return get_metric_code_by_name(metric_name)


@_make_tool
def list_years_for_company_tool(company_id: int) -> List[int]:
    """Return the fiscal years for which a company has reports.

    Args:
        company_id: Internal numeric identifier of the company.

    Returns:
        A sorted list of fiscal years (e.g. ``[1999, 2000, …]``).
    """

    return list_years_for_company(company_id)


@_make_tool
def get_report_id_tool(company_id: int, year: int) -> int:
    """Return the ``report_id`` for a given company and year.

    Args:
        company_id: Numeric company identifier as returned by
            :pyfunc:`get_company_id_tool`.
        year: Fiscal year of interest (e.g. ``2002``).

    Returns:
        The primary-key ``report_id`` linking to the metric values table.
    """

    return get_report_id(company_id, year)


@_make_tool
def get_metric_value_tool(report_id: int, metric_code: str) -> float:
    """Return the *absolute* numeric value for the specified metric.

    Args:
        report_id: Identifier of the annual report that contains the metric.
        metric_code: Short code of the metric (e.g. ``"IA"``).

    Returns:
        The stored numeric value (always positive) as a Python ``float``.
    """

    return get_metric_value(report_id, metric_code)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – exposed for completeness
# ---------------------------------------------------------------------------


@_make_tool
def get_raw_metric_string_tool(report_id: int, metric_code: str) -> str:
    """Return the verbatim *raw* string for the metric value.

    Args:
        report_id: Identifier of the annual report.
        metric_code: Metric short code whose raw value is requested.

    Returns:
        The textual value as seen in the filing (contains $, commas, etc.).
    """

    return get_raw_metric_string(report_id, metric_code)


@_make_tool
def get_metric_unit_tool(metric_code: str) -> str:
    """Return the measurement unit associated with a metric.

    Args:
        metric_code: Short metric identifier (e.g. ``"IA"``).

    Returns:
        A string such as ``"USD_thousands"``.
    """

    return get_metric_unit(metric_code)


###############################################################################
# Public list of tool callables expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    search_companies_tool,
    get_company_id_tool,
    list_metric_codes_tool,
    get_metric_code_by_name_tool,
    list_years_for_company_tool,
    get_report_id_tool,
    get_metric_value_tool,
    get_raw_metric_string_tool,  # distraction
    get_metric_unit_tool,        # distraction
]
