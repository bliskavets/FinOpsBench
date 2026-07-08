from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers from *tools_augmented.py* as **smolagents** compatible
Tool objects.  Each wrapper is decorated with ``@_make_tool`` so that the
library can automatically derive the JSON schema that is required for tool
calling.

IMPORTANT:  *smolagents* is strict about docstrings – **every** parameter that
appears in the signature must be documented in an ``Args:`` section.  A missing
parameter description causes the package to raise a
``DocstringParsingException`` during import time.  Therefore the docstrings
below explicitly list all parameters and the return value for each wrapper.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business logic (already implemented elsewhere)                    
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_investments,
    get_investment_name,
    list_investment_transactions,
    get_transaction_metric,
    list_metrics_for_transaction,
    convert_to_percentage,
    get_total_expenses_for_investment,
)

# ---------------------------------------------------------------------------
# Thin wrappers – decorated so that *smolagents* can introspect the signature
# ---------------------------------------------------------------------------


@_make_tool
def search_investments_tool(keyword: str) -> List[int]:
    """Return investment IDs whose *name* contains **keyword** (case-insensitive).

    Args:
        keyword: Sub-string that must appear in the investment name.

    Returns:
        A list of matching investment IDs ordered by insertion.
    """

    return search_investments(keyword)


@_make_tool
def get_investment_name_tool(investment_id: int) -> Optional[str]:
    """Resolve *investment_id* to its human-readable name.

    Args:
        investment_id: Primary-key of the investment record.

    Returns:
        The investment name, or **None** if the ID is unknown.
    """

    return get_investment_name(investment_id)


@_make_tool
def list_investment_transactions_tool(
    investment_id: int, fiscal_year: Optional[int] = None
) -> List[int]:
    """List transaction IDs for a given investment.

    Args:
        investment_id: ID of the investment to inspect.
        fiscal_year: Optional fiscal-year filter.  If provided, only
            transactions from that year are returned; otherwise transactions
            from all years are included.

    Returns:
        A list of transaction IDs sorted by insertion order.
    """

    return list_investment_transactions(investment_id, fiscal_year)


@_make_tool
def get_transaction_metric_tool(transaction_id: int, metric: str) -> Optional[float]:
    """Fetch a numeric *metric* (in millions) for the specified transaction.

    Args:
        transaction_id: Transaction primary-key.
        metric: Metric name, e.g. ``"proceeds"`` or ``"gain"`` (case-insensitive).

    Returns:
        The metric value in millions of USD, or **None** if absent.
    """

    return get_transaction_metric(transaction_id, metric)


@_make_tool
def list_metrics_for_transaction_tool(transaction_id: int) -> List[str]:
    """Return the available metric names for a transaction.

    Args:
        transaction_id: Numeric ID of the transaction whose metrics you want
            to enumerate.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """

    return list_metrics_for_transaction(transaction_id)


@_make_tool
def convert_to_percentage_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> Optional[str]:
    """Convert *numerator/denominator* into a percentage string.

    Args:
        numerator: Top of the ratio.
        denominator: Bottom of the ratio.
        decimals: Number of decimal places to include in the output (defaults
            to **1**).

    Returns:
        A formatted percentage such as ``"93.4%"`` or **None** if
        *denominator* equals zero.
    """

    return convert_to_percentage(numerator, denominator, decimals)


@_make_tool
def get_total_expenses_for_investment_tool(investment_id: int, fiscal_year: int) -> Optional[float]:
    """Aggregate *expenses* for an investment in a given fiscal year.

    This tool is supplementary – it is **not** required for the optimal
    Clearwire solution but is exposed for completeness.

    Args:
        investment_id: Numeric ID of the investment.
        fiscal_year: Fiscal year for which to sum expenses.

    Returns:
        Total expenses (in millions) or **None** if no data are available.
    """

    return get_total_expenses_for_investment(investment_id, fiscal_year)


# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*                                 
# ---------------------------------------------------------------------------

TOOLS = [
    search_investments_tool,
    get_investment_name_tool,
    list_investment_transactions_tool,
    get_transaction_metric_tool,
    list_metrics_for_transaction_tool,
    convert_to_percentage_tool,
    get_total_expenses_for_investment_tool,
]
