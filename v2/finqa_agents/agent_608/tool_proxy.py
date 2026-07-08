from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-database helper functions as *smolagents* tools.
Every wrapper must contain a **parsable docstring** so that the
`smolagents` JSON-schema generator can succeed.  We therefore follow the
Google-style docstring convention and document *all* parameters and
return types explicitly.
"""

from typing import List, Tuple, Optional, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_programmes_for_company,
    list_period_labels_for_programme,
    get_programme_id,
    get_period_id,
    get_average_price,
    get_remaining_authorised_usd,
    calculate_possible_share_count,
    list_daily_transactions,
)

###############################################################################
# Thin wrappers – only convert the plain Python functions into smolagents
# compatible tools.  All business logic remains in *tools_augmented.py*.
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return a sorted list of companies that have at least one buy-back programme.

    Returns:
        List[str]: Alphabetically sorted company names (e.g. ["Motorola"]).
    """

    return list_companies()


@_make_tool
def list_programmes_for_company_tool(company: str) -> List[Tuple[int, str]]:
    """List all repurchase programmes that belong to a company.

    Args:
        company (str): Exact company name as stored in the DB (case-sensitive).

    Returns:
        List[Tuple[int, str]]: Tuples of `(programme_id, programme_name)`.
    """

    return list_programmes_for_company(company)


@_make_tool
def list_period_labels_for_programme_tool(programme_id: int) -> List[str]:
    """Return the human-readable period labels for a programme.

    Args:
        programme_id (int): Primary-key id of the repurchase programme.

    Returns:
        List[str]: Labels such as "10/2/05 to 10/29/05".
    """

    return list_period_labels_for_programme(programme_id)


@_make_tool
def get_programme_id_tool(company: str, programme_name: str) -> Optional[int]:
    """Resolve a `(company, programme_name)` pair to its internal id.

    Args:
        company (str): Company name.
        programme_name (str): Full name of the repurchase programme.

    Returns:
        Optional[int]: The programme id if found, otherwise *None*.
    """

    return get_programme_id(company, programme_name)


@_make_tool
def get_period_id_tool(label: str) -> Optional[int]:
    """Convert a period label into its primary-key id.

    Args:
        label (str): Human-readable period label.

    Returns:
        Optional[int]: Period id or *None* when absent.
    """

    return get_period_id(label)


@_make_tool
def get_average_price_tool(period_id: int) -> float:
    """Fetch the average execution price for a period.

    Args:
        period_id (int): Primary-key id of the period.

    Returns:
        float: Average share price in USD.
    """

    return get_average_price(period_id)


@_make_tool
def get_remaining_authorised_usd_tool(period_id: int) -> float:
    """Return the remaining authorised amount (USD) at the end of a period.

    Args:
        period_id (int): Primary-key id of the period.

    Returns:
        float: Remaining authorisation in US dollars.
    """

    return get_remaining_authorised_usd(period_id)


@_make_tool
def calculate_possible_share_count_tool(max_value_usd: float, average_price_usd: float) -> int:
    """Compute the number of shares that could be bought.

    Args:
        max_value_usd (float): Dollar amount that can be spent.
        average_price_usd (float): Average price per share in USD.

    Returns:
        int: Approximate integer number of shares purchasable.
    """

    return calculate_possible_share_count(max_value_usd, average_price_usd)


@_make_tool
def list_daily_transactions_tool(period_label: str) -> List[Dict[str, Any]]:
    """Return detailed daily transactions for a period (mainly a decoy tool).

    Args:
        period_label (str): Human-readable period label.

    Returns:
        List[Dict[str, Any]]: Each dict contains `txn_date`, `shares`, `price_usd`.
    """

    return list_daily_transactions(period_label)


###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    list_programmes_for_company_tool,
    list_period_labels_for_programme_tool,
    get_programme_id_tool,
    get_period_id_tool,
    get_average_price_tool,
    get_remaining_authorised_usd_tool,
    calculate_possible_share_count_tool,
    list_daily_transactions_tool,  # decoy
]
