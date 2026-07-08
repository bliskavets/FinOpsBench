from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that wraps the public functions exposed by
``tools_augmented.py`` with the ``@smolagents.tools.tool`` decorator so that
HuggingFace's *smolagents* runtime can discover and invoke them.  The
``agent_runner.py`` script simply imports the list ``TOOLS`` defined below and
feeds it into ``ToolCallingAgent``.

The only gotcha: *smolagents* **requires** that every parameter appearing in a
function's signature is also documented in its docstring (otherwise it cannot
build an OpenAI-function-calling JSON schema).  The previous iteration of this
file omitted those parameter descriptions, which triggered the
``DocstringParsingException`` you observed.  This version supplies complete
Google-style ``Args`` / ``Returns`` sections for each tool.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years_with_dividend_data,
    get_quarterly_dividend_rates,
    get_quarterly_dividend_payments,
    get_dividend_rate,
    get_dividend_payment,
    list_corporate_actions,
)

###############################################################################
# Tool wrappers – each exposes a single underlying helper from tools_augmented
###############################################################################


@_make_tool
def list_years_with_dividend_data_tool() -> List[int]:
    """Return a sorted list of fiscal years that contain dividend data.

    Returns:
        List[int]: Distinct fiscal years (e.g., ``[2013, 2014, 2015, ...]``).
    """

    return list_years_with_dividend_data()


@_make_tool
def get_quarterly_dividend_rates_tool(year: int) -> List[Dict[str, float]]:
    """Retrieve the *per-share* dividend declared for each quarter.

    Args:
        year (int): Fiscal year of interest (for example ``2014``).

    Returns:
        List[dict]: Each dictionary contains two keys – ``quarter`` (1-4) and
        ``amount_per_share`` (USD).
    """

    return get_quarterly_dividend_rates(year)


@_make_tool
def get_quarterly_dividend_payments_tool(year: int) -> List[Dict[str, float]]:
    """Retrieve the *total cash dividend* paid (USD millions) in each quarter.

    Args:
        year (int): Fiscal year (e.g., ``2014``).

    Returns:
        List[dict]: Each dictionary contains ``quarter`` (1-4) and
        ``total_amount_millions`` (USD millions).
    """

    return get_quarterly_dividend_payments(year)


@_make_tool
def get_dividend_rate_tool(year: int, quarter: int) -> Optional[float]:
    """Return the per-share dividend (USD) for a specific quarter.

    Args:
        year (int): Fiscal year (e.g., ``2014``).
        quarter (int): Quarter number (1-4).

    Returns:
        float | None: Dividend per share in USD, or ``None`` if unavailable.
    """

    return get_dividend_rate(year, quarter)


@_make_tool
def get_dividend_payment_tool(year: int, quarter: int) -> Optional[float]:
    """Return the aggregate cash dividend (USD millions) paid in a quarter.

    Args:
        year (int): Fiscal year.
        quarter (int): Quarter number (1-4).

    Returns:
        float | None: Cash amount in USD millions, or ``None`` if unavailable.
    """

    return get_dividend_payment(year, quarter)


@_make_tool
def list_corporate_actions_tool(year: Optional[int] = None) -> List[Dict[str, str]]:
    """List corporate actions (mergers, repurchases, etc.).

    Args:
        year (int, optional): If provided, filters actions to that calendar
            year.  When *None*, actions from **all** years are returned.

    Returns:
        List[dict]: Each dictionary contains ``date``, ``type`` and ``notes``.
    """

    return list_corporate_actions(year)

###############################################################################
# The registry ingested by agent_runner.py
###############################################################################

TOOLS = [
    list_years_with_dividend_data_tool,
    get_quarterly_dividend_rates_tool,
    get_quarterly_dividend_payments_tool,
    get_dividend_rate_tool,
    get_dividend_payment_tool,
    list_corporate_actions_tool,
]
