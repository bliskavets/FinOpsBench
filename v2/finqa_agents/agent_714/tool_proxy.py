from __future__ import annotations

"""tool_proxy.py – Expose helpers from *tools_augmented.py* as JSON-schema
aware tools for the *smolagents* framework used by ``agent_runner.py``.

Each wrapper must have a full Google-/NumPy-style docstring so that
*smolagents* can automatically derive the JSON schema.  Therefore every
parameter **must** be documented under an ``Args`` section.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (actual business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_name,
    list_fiscal_periods,
    get_fiscal_period_id,
    list_account_types,
    get_account_id,
    get_account_balance,
    get_account_balance_by_names,
    calculate_absolute_change,
    calculate_percentage_change,
    get_random_inventory_level,
)

###############################################################################
#                         ───  WRAPPED TOOL FUNCTIONS  ───                    #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic database.

    Returns:
        List[str]: Company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def get_company_id_by_name_tool(exact_name: str) -> int:
    """Return the *internal* numeric ID for a company.

    Args:
        exact_name (str): The **exact** company name as it appears in the
            database (case-sensitive).

    Returns:
        int: Internal company identifier.
    """

    return get_company_id_by_name(exact_name)


@_make_tool
def list_fiscal_periods_tool(company_id: int, period_type: str = "ANNUAL") -> List[Tuple[int, int]]:
    """List fiscal periods for a company.

    Args:
        company_id (int): Internal company identifier returned by
            ``get_company_id_by_name``.
        period_type (str, optional): Either ``'ANNUAL'`` or ``'QUARTER'``.
            Defaults to ``'ANNUAL'``.

    Returns:
        List[Tuple[int, int]]: Each tuple contains ``(period_id, year)``.
    """

    return list_fiscal_periods(company_id, period_type)


@_make_tool
def get_fiscal_period_id_tool(company_id: int, year: int, period_type: str = "ANNUAL") -> int:
    """Return the unique ID of a company’s fiscal period.

    Args:
        company_id (int): Internal company identifier.
        year (int): Fiscal year (e.g., 2004).
        period_type (str, optional): ``'ANNUAL'`` or ``'QUARTER'``.
            Defaults to ``'ANNUAL'``.

    Returns:
        int: Internal fiscal-period identifier.
    """

    return get_fiscal_period_id(company_id, year, period_type)


@_make_tool
def list_account_types_tool() -> List[str]:
    """Return all account-type names defined in the database.

    Returns:
        List[str]: Account-type names (e.g., *Cash & Cash Equivalents*).
    """

    return list_account_types()


@_make_tool
def get_account_id_tool(company_id: int, account_type_name: str) -> int:
    """Return the internal account ID for a company / account-type pair.

    Args:
        company_id (int): Internal company identifier.
        account_type_name (str): Account-type name (must match exactly).

    Returns:
        int: Internal account identifier.
    """

    return get_account_id(company_id, account_type_name)


@_make_tool
def get_account_balance_tool(account_id: int, fiscal_period_id: int, balance_type: str) -> float:
    """Return a numeric account balance.

    Args:
        account_id (int): Internal account identifier.
        fiscal_period_id (int): Internal fiscal-period identifier.
        balance_type (str): Either ``'BEGINNING'`` or ``'END'`` (case-insensitive).

    Returns:
        float: Balance amount expressed in *thousands* of USD.
    """

    return get_account_balance(account_id, fiscal_period_id, balance_type)


@_make_tool
def get_account_balance_by_names_tool(
    company_name: str,
    account_type_name: str,
    year: int,
    balance_type: str,
) -> float:
    """Convenience wrapper around ``get_account_balance`` that uses names.

    Args:
        company_name (str): Exact company name.
        account_type_name (str): Account-type name.
        year (int): Fiscal year (e.g., 2004).
        balance_type (str): ``'BEGINNING'`` or ``'END'``.

    Returns:
        float: Requested balance (thousands USD).
    """

    return get_account_balance_by_names(company_name, account_type_name, year, balance_type)


@_make_tool
def calculate_absolute_change_tool(start_balance: float, end_balance: float) -> float:
    """Return the absolute change ``end_balance − start_balance``.

    Args:
        start_balance (float): Beginning balance.
        end_balance (float): Ending balance.

    Returns:
        float: Absolute change (negative indicates a decrease).
    """

    return calculate_absolute_change(start_balance, end_balance)


@_make_tool
def calculate_percentage_change_tool(start_balance: float, end_balance: float) -> float:
    """Return the percentage change relative to the *start* balance.

    Args:
        start_balance (float): Beginning balance.
        end_balance (float): Ending balance.

    Returns:
        float: Percentage change.  A positive value indicates a decrease.
    """

    return calculate_percentage_change(start_balance, end_balance)


@_make_tool
def get_random_inventory_level_tool(company_name: str, year: int) -> float:
    """Return a random inventory figure (serves as a distraction tool).

    Args:
        company_name (str): Exact company name.
        year (int): Fiscal year of interest.

    Returns:
        float: Random inventory level (thousands USD).
    """

    return get_random_inventory_level(company_name, year)


###############################################################################
#                                ─── EXPORT ───                              #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_by_name_tool,
    list_fiscal_periods_tool,
    get_fiscal_period_id_tool,
    list_account_types_tool,
    get_account_id_tool,
    get_account_balance_tool,
    get_account_balance_by_names_tool,
    calculate_absolute_change_tool,
    calculate_percentage_change_tool,
    get_random_inventory_level_tool,
]
