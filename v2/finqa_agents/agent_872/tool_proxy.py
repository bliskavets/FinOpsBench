from __future__ import annotations

"""tool_proxy.py – expose functions from tools_augmented.py as *smolagents*
compatible tools.

Each wrapper is decorated with @_make_tool so that the *smolagents* library can
build an OpenAI-functions JSON schema from the signature **and** the docstring.
For that reason **every** parameter appearing in the function signature is
explicitly documented in a Google-style *Args* section, and the *Returns*
section is likewise present.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_company_id,
    list_statement_ids,
    get_statement_version,
    get_statement_value,
    list_adjustments,
    get_adjustment_amount_by_keyword,
    get_quarterly_metric,
)

###############################################################################
#                               Low-level tools                               #
###############################################################################


@_make_tool
def find_company_id_tool(name_keyword: str) -> Optional[int]:
    """Locate the *company_id* whose name contains the provided keyword.

    Args:
        name_keyword (str): Case-insensitive substring expected to appear in the
            *company_name* column.

    Returns:
        Optional[int]: The matching company_id if found, otherwise **None**.
    """
    return find_company_id(name_keyword)


@_make_tool
def list_statement_ids_tool(company_id: int, year: int, statement_type: str) -> List[int]:
    """Return all statement IDs that satisfy the supplied filters.

    Args:
        company_id (int): Primary-key of the company.
        year (int): Fiscal year of interest (e.g. 2016).
        statement_type (str): Statement type such as "net_revenue".

    Returns:
        List[int]: A list of matching statement_id integers (possibly empty).
    """
    return list_statement_ids(company_id, year, statement_type)


@_make_tool
def get_statement_version_tool(statement_id: int) -> Optional[str]:
    """Return the *version* tag (e.g. "reported", "pro-forma") for a statement.

    Args:
        statement_id (int): Primary-key of the statement.

    Returns:
        Optional[str]: Version string if the statement exists; otherwise **None**.
    """
    return get_statement_version(statement_id)


@_make_tool
def get_statement_value_tool(statement_id: int) -> Optional[int]:
    """Fetch the value (in millions) recorded for a statement.

    Args:
        statement_id (int): Primary-key of the statement.

    Returns:
        Optional[int]: The value_millions field if the statement exists; otherwise **None**.
    """
    return get_statement_value(statement_id)


@_make_tool
def list_adjustments_tool(statement_id: int) -> List[Dict[str, Any]]:
    """Retrieve every adjustment linked to a financial statement.

    Args:
        statement_id (int): Primary-key of the parent statement.

    Returns:
        List[Dict[str, Any]]: Each dict contains "adjustment_id", "description",
            and "amount_millions" keys.
    """
    return list_adjustments(statement_id)


@_make_tool
def get_adjustment_amount_by_keyword_tool(statement_id: int, keyword: str) -> Optional[int]:
    """Return the signed adjustment amount whose description contains a keyword.

    Args:
        statement_id (int): Primary-key of the parent statement.
        keyword (str): Case-insensitive substring to search for in the description.

    Returns:
        Optional[int]: The signed amount_millions if found; otherwise **None**.
    """
    return get_adjustment_amount_by_keyword(statement_id, keyword)


@_make_tool
def get_quarterly_metric_tool(company_id: int, fiscal_quarter: str, metric: str) -> Optional[float]:
    """Fetch a miscellaneous quarterly metric (mostly a distractor).

    Args:
        company_id (int): Company identifier.
        fiscal_quarter (str): Quarter label (e.g. "Q1-2016").
        metric (str): Name of the metric to retrieve (e.g. "wind_speed").

    Returns:
        Optional[float]: Metric value if present; otherwise **None**.
    """
    return get_quarterly_metric(company_id, fiscal_quarter, metric)

###############################################################################
#                         High-level convenience tool                         #
###############################################################################


@_make_tool
def compute_adjusted_net_revenue_tool(
    company_keyword: str = "Entergy Wholesale Commodities", year: int = 2016
) -> str:
    """Compute 2016 net revenue excluding the FitzPatrick reimbursement gain.

    Args:
        company_keyword (str): Substring identifying the company. Defaults to
            "Entergy Wholesale Commodities".
        year (int): Fiscal year of interest. Defaults to 2016.

    Returns:
        str: The adjusted net-revenue figure expressed as a string representing
            an integer number of millions (e.g. "1501").
    """

    company_id = find_company_id(company_keyword)
    if company_id is None:
        raise ValueError("Company not found in database.")

    stmt_ids = list_statement_ids(company_id, year, "net_revenue")
    reported_stmt_id = next(
        (sid for sid in stmt_ids if get_statement_version(sid) == "reported"), None
    )
    if reported_stmt_id is None:
        raise ValueError("Reported statement not located.")

    reported_val = get_statement_value(reported_stmt_id)
    fitz_gain = get_adjustment_amount_by_keyword(reported_stmt_id, "FitzPatrick reimbursement")
    if reported_val is None or fitz_gain is None:
        raise ValueError("Necessary data missing from database.")

    adjusted_val = reported_val - fitz_gain
    return str(adjusted_val)

###############################################################################
#                               Tool registry                                 #
###############################################################################

TOOLS = [
    # High-level helper
    compute_adjusted_net_revenue_tool,

    # Low-level building blocks
    find_company_id_tool,
    list_statement_ids_tool,
    get_statement_version_tool,
    get_statement_value_tool,
    list_adjustments_tool,
    get_adjustment_amount_by_keyword_tool,
    get_quarterly_metric_tool,  # distractor
]