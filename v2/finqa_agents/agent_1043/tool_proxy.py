from __future__ import annotations

"""tool_proxy.py – Glue layer that exposes the augmented-environment helpers
as *smolagents* callable Tool objects.

The `agent_runner.py` script expects a module-level variable called `TOOLS`
containing the list of tool objects that the agent may invoke.  Here we:
  1. Import the raw implementation functions from *tools_augmented.py*.
  2. Wrap each one with the `@_make_tool` decorator provided by
     `smolagents.tools.tool` so that they become Tool objects with rich JSON
     schemas for automatic parameter validation.
  3. Collect the wrapped objects into the ordered list `TOOLS`.

Only the eight public-API helpers defined in `tools_augmented.py` are exposed –
that set is sufficient to solve the goodwill-percentage-increase task while
keeping the surface area small.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id,
    get_account_id,
    get_statement_id,
    get_account_balance_by_statement,
    compute_absolute_change,
    convert_change_to_percentage,
    list_accounts_for_company,
    get_average_goodwill,
)

###############################################################################
# Individual tool wrappers                                                    #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the unique identifier for a company.

    Args:
        company_name: Exact (case-insensitive) company name.

    Returns:
        Integer primary key identifying *company_name* in the database.
    """

    return get_company_id(company_name)


@_make_tool
def get_account_id_tool(account_name: str) -> int:  # noqa: D401
    """Return the unique identifier for an account.

    Args:
        account_name: Human-readable account name (e.g., "Goodwill").

    Returns:
        Integer primary key identifying the account in the database.
    """

    return get_account_id(account_name)


@_make_tool
def get_statement_id_tool(company_id: int, fiscal_year: int) -> int:  # noqa: D401
    """Return the statement_id for *(company_id, fiscal_year)*.

    Args:
        company_id: ID obtained from `get_company_id`.
        fiscal_year: Four-digit fiscal year (e.g., 2017).

    Returns:
        statement_id corresponding to the requested record.
    """

    return get_statement_id(company_id, fiscal_year)


@_make_tool
def get_account_balance_by_statement_tool(statement_id: int, account_id: int) -> float:  # noqa: D401
    """Return the monetary balance (thousands USD) for an account on a statement.

    Args:
        statement_id: Financial statement identifier.
        account_id: Account identifier (e.g., ID for "Goodwill").

    Returns:
        Recorded amount in *thousands* of U.S. dollars.
    """

    return get_account_balance_by_statement(statement_id, account_id)


@_make_tool
def compute_absolute_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute *new_value – old_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: Updated numeric value.

    Returns:
        Difference (positive means increase).
    """

    return compute_absolute_change(old_value, new_value)


@_make_tool
def convert_change_to_percentage_tool(original_value: float, change: float) -> float:  # noqa: D401
    """Convert an absolute change into a percentage of the original value.

    Args:
        original_value: Denominator value.
        change: Numerator value representing the change.

    Returns:
        Percentage value (e.g., 16.3 for 16.3%).
    """

    return convert_change_to_percentage(original_value, change)


@_make_tool
def list_accounts_for_company_tool(company_name: str) -> List[str]:  # noqa: D401
    """List all distinct account names that appear for *company_name*.

    Args:
        company_name: Exact company name.

    Returns:
        List of account names present for the company in any statement.
    """

    return list_accounts_for_company(company_name)


@_make_tool
def get_average_goodwill_tool(company_name: str) -> float:  # noqa: D401
    """Return the average goodwill across all years for a company.

    Args:
        company_name: Exact company name.

    Returns:
        Average goodwill expressed in thousands of USD.
    """

    return get_average_goodwill(company_name)

###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_account_id_tool,
    get_statement_id_tool,
    get_account_balance_by_statement_tool,
    compute_absolute_change_tool,
    convert_change_to_percentage_tool,
    list_accounts_for_company_tool,
    get_average_goodwill_tool,
]
