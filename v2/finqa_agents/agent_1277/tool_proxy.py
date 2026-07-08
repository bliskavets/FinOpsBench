from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions found in ``tools_augmented.py`` as *smolagents*
callable tools.  Each helper is wrapped with the ``@_make_tool`` decorator and
provided with a Google-style docstring that fully documents its parameters and
return values—something required by *smolagents* when auto-generating the JSON
schemas for tool invocation.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    get_company_id,
    get_reports_for_company,
    list_categories,
    get_depreciation_amount,
    compute_difference,
)

###############################################################################
#                                Wrappers                                     #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of all companies.

    Returns:
        List[str]: Company names sorted A→Z.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Exact company name as stored in the database.

    Returns:
        Optional[int]: The company id, or ``None`` if the name is absent.
    """

    return get_company_id(company_name)


@_make_tool
def get_reports_for_company_tool(
    company_id: int,
    report_type: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[Dict]:
    """Return reports issued by a company that satisfy the optional filters.

    Args:
        company_id (int): Numeric id of the company.
        report_type (Optional[str]): Restrict to a specific report type (e.g., "Schedule III").
        start_year (Optional[int]): Earliest fiscal year to include (inclusive).
        end_year (Optional[int]): Latest fiscal year to include (inclusive).

    Returns:
        List[Dict]: Each element has keys ``report_id``, ``fiscal_year`` and ``report_type``.
    """

    return get_reports_for_company(
        company_id=company_id,
        report_type=report_type,
        start_year=start_year,
        end_year=end_year,
    )


@_make_tool
def list_categories_tool(report_id: int) -> List[str]:
    """List all depreciation categories available inside a report.

    Args:
        report_id (int): Identifier of the report obtained from
            :pyfunc:`get_reports_for_company_tool`.

    Returns:
        List[str]: Sorted list of category names appearing in the report.
    """

    return list_categories(report_id)


@_make_tool
def get_depreciation_amount_tool(report_id: int, category: str) -> Optional[int]:
    """Retrieve the amount (in thousands USD) for a depreciation category.

    Args:
        report_id (int): Identifier of the relevant report.
        category (str): Depreciation category name (e.g., "deductions").

    Returns:
        Optional[int]: The amount in thousands, or ``None`` if the category
        is not present within the report.
    """

    return get_depreciation_amount(report_id, category)


@_make_tool
def compute_difference_tool(later_amount: int, earlier_amount: int) -> int:
    """Compute the arithmetic difference ``later_amount − earlier_amount``.

    Args:
        later_amount (int): Amount representing the *later* period.
        earlier_amount (int): Amount representing the *earlier* period.

    Returns:
        int: The resulting difference.  A positive value indicates an increase.
    """

    return compute_difference(later_amount, earlier_amount)


###############################################################################
#                               Public list                                   #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    get_reports_for_company_tool,
    list_categories_tool,
    get_depreciation_amount_tool,
    compute_difference_tool,
]
