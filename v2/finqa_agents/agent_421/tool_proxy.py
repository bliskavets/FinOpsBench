from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` that contains **all** callable wrappers an LLM
agent is allowed to invoke.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that the *smolagents* runtime can auto-generate
JSON schemas for function calling.

The most common cause of runtime failures is an *incomplete* docstring:  the
library insists that every parameter appearing in the function signature be
mentioned in the docstring *with a short description*.  Therefore, every tool
below follows the Google-style docstring convention with an explicit *Args*
section.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real implementations from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_annual_interest,
    get_annual_interest,
    list_quarters_for_year,
    get_quarterly_interest,
    get_financial_statement_item,
    list_debt_issuances,
)

###############################################################################
# Primary tools – required for the optimal reasoning path                     #
###############################################################################

@_make_tool
def list_years_with_annual_interest_tool() -> List[int]:
    """Return all fiscal years that have a *single* annual interest-payment entry.

    Returns:
        List[int]: Sorted list of years present in the
        ``interest_payments_yearly`` table.
    """

    return list_years_with_annual_interest()


@_make_tool
def get_annual_interest_tool(year: int) -> Optional[float]:
    """Fetch the annual interest paid (in millions USD) for *year*.

    Args:
        year (int): Fiscal year whose interest-payment amount is needed.

    Returns:
        float | None: Amount in millions of USD or ``None`` if *year* is
        missing from the annual table.
    """

    return get_annual_interest(year)


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """List the quarters that contain interest-payment data for *year*.

    Args:
        year (int): Fiscal year of interest (e.g., 2010).

    Returns:
        List[int]: A list containing the quarter numbers (1–4) for which data
        exists in the ``interest_payments_quarterly`` table.
    """

    return list_quarters_for_year(year)


@_make_tool
def get_quarterly_interest_tool(year: int, quarter: int) -> Optional[float]:
    """Retrieve the interest paid in a specific quarter.

    Args:
        year (int): Fiscal year (e.g., 2010).
        quarter (int): Quarter number (1, 2, 3, or 4).

    Returns:
        float | None: Interest paid (millions USD) for the specified quarter,
        or ``None`` if the (year, quarter) pair does not exist.
    """

    return get_quarterly_interest(year, quarter)

###############################################################################
# Supplementary / distraction tools – not needed for the correct answer      #
###############################################################################

@_make_tool
def get_financial_statement_item_tool(year: int, item_name: str) -> Optional[float]:
    """Return the value of an arbitrary financial-statement metric.

    Args:
        year (int): Fiscal year.
        item_name (str): Name of the metric (e.g., "revenue").

    Returns:
        float | None: Metric value in millions USD, or ``None`` if absent.
    """

    return get_financial_statement_item(year, item_name)


@_make_tool
def list_debt_issuances_tool(
    min_amount: float = 0.0,
    max_amount: float = 10_000.0,
) -> List[Dict[str, Any]]:
    """List debt issuances whose notional amount falls in the given range.

    Args:
        min_amount (float, optional): *Inclusive* minimum notional amount in
            millions USD.  Defaults to 0.0.
        max_amount (float, optional): *Inclusive* maximum notional amount in
            millions USD.  Defaults to 10,000.0.

    Returns:
        List[dict]: Each dict contains ``id``, ``issue_date``,
        ``amount_million``, ``coupon_percent``, and ``maturity_year`` keys.
    """

    return list_debt_issuances(min_amount, max_amount)

###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_years_with_annual_interest_tool,
    get_annual_interest_tool,
    list_quarters_for_year_tool,
    get_quarterly_interest_tool,
    get_financial_statement_item_tool,
    list_debt_issuances_tool,
]
