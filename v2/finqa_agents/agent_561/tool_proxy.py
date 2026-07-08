from __future__ import annotations

"""tool_proxy.py

Expose all domain-specific helper functions from tools_augmented.py as
*smolagents* tools so that *agent_runner.py* can simply import `TOOLS` and pass
it to a `ToolCallingAgent`.

Each function is wrapped with the `@smolagents.tools.tool` decorator – alias
`_make_tool` – which turns the Python callable into a *Tool* object that the
agent can invoke via the OpenAI function-calling interface.
"""

from typing import List, Dict

from tools_augmented import (
    find_fiscal_year_id,
    get_component_amount,
    compute_difference,
    list_company_tickers,
    get_full_balance_breakdown,
    random_nonfinancial_fact,
)

# The smolagents decorator that converts a function into a Tool object.
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – directly required to solve the task                            #
###############################################################################


@_make_tool
def find_fiscal_year_id_tool(ticker: str, year: int) -> int:  # noqa: D401
    """Return the internal fiscal-year identifier.

    Args:
        ticker: Stock-ticker symbol (e.g., "SNPS").
        year:   Fiscal year that ends on 31-Oct-<year>.

    Returns:
        The primary-key *fy_id* for the requested fiscal year.
    """

    return find_fiscal_year_id(ticker, year)


@_make_tool
def get_component_amount_tool(fy_id: int, component_name: str) -> int:  # noqa: D401
    """Fetch a balance-sheet *component* amount (in thousands of USD).

    Args:
        fy_id:          Internal fiscal-year identifier.
        component_name: Component label (e.g., "closing_balance").

    Returns:
        Monetary amount (in thousands of USD) for the requested component.
    """

    return get_component_amount(fy_id, component_name)


@_make_tool
def compute_difference_tool(minuend: int, subtrahend: int) -> int:  # noqa: D401
    """Return *minuend − subtrahend*.

    Args:
        minuend:    The value to subtract *from*.
        subtrahend: The value that will be subtracted.

    Returns:
        Arithmetic difference *minuend − subtrahend*.
    """

    return compute_difference(minuend, subtrahend)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def list_company_tickers_tool() -> List[str]:  # noqa: D401
    """List all ticker symbols present in the database.

    Returns:
        A list of stock-ticker strings (e.g., ["ACME", "SNPS", …]).
    """

    return list_company_tickers()


@_make_tool
def get_full_balance_breakdown_tool(ticker: str, year: int) -> Dict[str, int]:  # noqa: D401
    """Return every balance component for *ticker* and *year*.

    Args:
        ticker: Stock-ticker symbol whose data should be retrieved.
        year:   Fiscal reporting year (e.g., 2011).

    Returns:
        A mapping from component names to amounts (in thousands of USD).
    """

    return get_full_balance_breakdown(ticker, year)


@_make_tool
def random_nonfinancial_fact_tool() -> str:  # noqa: D401
    """Return an unrelated fun fact (pure distraction)."""

    return random_nonfinancial_fact()

###############################################################################
# List consumed by agent_runner.py                                           #
###############################################################################

TOOLS = [
    find_fiscal_year_id_tool,
    get_component_amount_tool,
    compute_difference_tool,
    list_company_tickers_tool,
    get_full_balance_breakdown_tool,
    random_nonfinancial_fact_tool,
]
