from __future__ import annotations

"""tool_proxy.py
Expose the augmented-finance helper functions as *smolagents* tools so that
`agent_runner.py` can import the list `TOOLS` and build a `ToolCallingAgent`
on top of them.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (REAL logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_income_statement_amount,
    get_eps_value,
    calculate_weighted_avg_shares,
    get_random_financial_fact,
    get_company_metadata,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that *smolagents* can
# introspect their signature & docstring.  The wrappers just delegate the call
# to the underlying helper and do **no additional work**.
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year for which any income-statement data exists.

    Args:
        None
    Returns:
        List[int]: Distinct fiscal years present in the synthetic DB.
    """

    return list_available_years()


@_make_tool
def get_income_statement_amount_tool(
    year: int,
    line_item: str,
    presentation: str = "reported",
) -> float:
    """Fetch the amount (in millions USD) of a particular income-statement line.

    Args:
        year: Fiscal year (e.g. 2005).
        line_item: Line-item name (case-insensitive), e.g. "Net Income".
        presentation: Either "reported" (default) or "pro_forma".
    Returns:
        float: Amount in millions of USD.
    """

    return get_income_statement_amount(year, line_item, presentation)


@_make_tool
def get_eps_value_tool(
    year: int,
    eps_type: str = "basic",
    presentation: str = "reported",
) -> float:
    """Retrieve an EPS figure for the specified fiscal year.

    Args:
        year: Fiscal year of interest (e.g. 2005).
        eps_type: "basic" (default) or "diluted".
        presentation: "reported" (default) or "pro_forma".
    Returns:
        float: EPS in USD/share.
    """

    return get_eps_value(year, eps_type, presentation)


@_make_tool
def calculate_weighted_avg_shares_tool(
    net_income_mil: float,
    basic_eps: float,
) -> float:
    """Compute weighted-average shares outstanding (in millions).

    Args:
        net_income_mil: Net income in millions of USD.
        basic_eps: Basic EPS in USD/share.
    Returns:
        float: Shares outstanding, rounded to one decimal place.
    """

    return calculate_weighted_avg_shares(net_income_mil, basic_eps)


# ---------------------------- Distraction tools -----------------------------

@_make_tool
def get_random_financial_fact_tool(year: int) -> str:
    """Return a random (likely irrelevant) financial fact for the given year.

    Args:
        year: Fiscal year for which a random fact should be selected.
    Returns:
        str: A random financial fact string.
    """

    return get_random_financial_fact(year)


@_make_tool
def get_company_metadata_tool(key: str) -> Optional[str]:
    """Fetch miscellaneous company metadata.

    Args:
        key: Metadata key to look up (e.g., "industry", "founded").
    Returns:
        Optional[str]: The metadata value if present, else ``None``.
    """

    return get_company_metadata(key)


# ---------------------------------------------------------------------------
# List of *smolagents* Tool objects that `agent_runner.py` expects to import
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    get_income_statement_amount_tool,
    get_eps_value_tool,
    calculate_weighted_avg_shares_tool,
    get_random_financial_fact_tool,
    get_company_metadata_tool,
]
