from __future__ import annotations

"""tool_proxy.py – exposes the tools available inside *tools_augmented.py*
so they can be consumed by HuggingFace's *smolagents* library.

Every helper function from *tools_augmented.py* is wrapped with the
`@_make_tool` decorator so the LLM can discover and invoke it during a run.
The list `TOOLS` is what `agent_runner.py` imports and feeds to the
`ToolCallingAgent` constructor.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    get_segment_id,
    list_accounts,
    get_account_id,
    get_segment_account_value,
    calculate_percentage_increase,
    format_percentage,
    get_macroeconomic_indicator,
)

###############################################################################
# Wrapper functions – each one simply forwards to the underlying implementation
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of every business segment stored in the database.

    Returns:
        List[str]: e.g. ["Utility", "Non-Utility Nuclear", "Parent & Other"].
    """

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Translate a *segment_name* to its internal numeric identifier.

    Args:
        segment_name (str): Exact segment label, such as "Utility".

    Returns:
        int: Primary-key ID for the provided segment name.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_accounts_tool() -> List[str]:
    """List all financial-statement account names that exist in the reference table.

    Returns:
        List[str]: e.g. ["Other Income", "Interest Charges", ...].
    """

    return list_accounts()


@_make_tool
def get_account_id_tool(account_name: str) -> int:
    """Resolve an account name to its numeric identifier.

    Args:
        account_name (str): The account label, e.g. "Other Income".

    Returns:
        int: Primary-key ID for *account_name*.
    """

    return get_account_id(account_name)


@_make_tool
def get_segment_account_value_tool(segment_id: int, account_id: int, year: int) -> float:
    """Fetch the dollar amount (in millions) for a given segment/account/year.

    Args:
        segment_id (int): ID obtained via ``get_segment_id_tool``.
        account_id (int): ID obtained via ``get_account_id_tool``.
        year (int): Fiscal year of interest, e.g. 2005.

    Returns:
        float: Amount in **millions** of U.S. dollars.
    """

    return get_segment_account_value(segment_id, account_id, year)


@_make_tool
def calculate_percentage_increase_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline figure.
        new_value (float): Updated figure.

    Returns:
        float: ``(new_value − old_value) / old_value × 100``.
    """

    return calculate_percentage_increase(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a numeric percent as a string with a trailing "%" sign.

    Args:
        value (float): The raw percentage value.
        decimals (int, optional): Number of decimal places to include. Defaults to 1.

    Returns:
        str: e.g. "40.5%".
    """

    return format_percentage(value, decimals)


@_make_tool
def get_macroeconomic_indicator_tool(indicator: str, year: int) -> float:
    """Retrieve a macro-economic indicator (mostly irrelevant – provided for completeness).

    Args:
        indicator (str): Indicator name, e.g. "CPI YoY%".
        year (int): Calendar year.

    Returns:
        float: The requested indicator value.
    """

    return get_macroeconomic_indicator(indicator, year)


# ---------------------------------------------------------------------------
# Export list of tool objects in the exact order we registered them above.
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    get_segment_id_tool,
    list_accounts_tool,
    get_account_id_tool,
    get_segment_account_value_tool,
    calculate_percentage_increase_tool,
    format_percentage_tool,
    get_macroeconomic_indicator_tool,
]
