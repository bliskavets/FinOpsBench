from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the callable tool-wrappers that HuggingFace *smolagents* requires.
Each wrapper is a *thin* shim over the real implementation living in
`tools_augmented.py`, decorated with `@_make_tool` so that smolagents can
extract an OpenAI-functions JSON schema from the docstring & annotations.

⚠️  Important: *smolagents* enforces that **every parameter mentioned in the
signature is documented in the docstring*.  Missing descriptions trigger
`DocstringParsingException`.  Hence all wrappers below include fully-specified
``Args`` / ``Returns`` sections.
"""

from typing import Optional, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_symbol,
    get_period_id,
    fetch_high_price,
    fetch_dividend,
    greater_than,
    boolean_and,
    list_all_company_symbols,
)

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def find_company_id_by_symbol_tool(symbol: str) -> Optional[int]:
    """Look-up helper: convert a stock-ticker *symbol* to the internal
    ``company_id`` used in the database.

    Args:
        symbol: Stock-ticker string (case-insensitive), e.g. "VNO".

    Returns:
        The numeric company identifier if the symbol exists, otherwise ``None``.
    """

    return find_company_id_by_symbol(symbol)


@_make_tool
def get_period_id_tool(company_id: int, fiscal_year: int, quarter: str) -> Optional[int]:
    """Return the *period_id* for a given (company, year, quarter) triple.

    Args:
        company_id: Value obtained from ``find_company_id_by_symbol_tool``.
        fiscal_year: Four-digit fiscal year, e.g. ``2011``.
        quarter: Quarter label – one of "1st", "2nd", "3rd", "4th".

    Returns:
        The corresponding period identifier, or ``None`` if not present.
    """

    return get_period_id(company_id, fiscal_year, quarter)


@_make_tool
def fetch_high_price_tool(period_id: int) -> Optional[float]:
    """Fetch the *high* share-price for the specified fiscal period.

    Args:
        period_id: Identifier from ``get_period_id_tool``.

    Returns:
        The high share-price as a ``float``; ``None`` if unavailable.
    """

    return fetch_high_price(period_id)


@_make_tool
def fetch_dividend_tool(period_id: int) -> Optional[float]:
    """Retrieve the dividend-per-share for the given fiscal period.

    Args:
        period_id: Identifier from ``get_period_id_tool``.

    Returns:
        Dividend value as ``float``; ``None`` if no dividend reported.
    """

    return fetch_dividend(period_id)


@_make_tool
def greater_than_tool(value_a: float, value_b: float) -> bool:
    """Numerical comparison utility.

    Args:
        value_a: First numeric value to compare.
        value_b: Second numeric value to compare.

    Returns:
        ``True`` if and only if ``value_a`` is *strictly* greater than
        ``value_b``; otherwise ``False``.
    """

    return greater_than(value_a, value_b)


@_make_tool
def boolean_and_tool(cond_a: bool, cond_b: bool) -> bool:
    """Logical AND helper.

    Args:
        cond_a: First boolean operand.
        cond_b: Second boolean operand.

    Returns:
        ``True`` only when *both* ``cond_a`` and ``cond_b`` are ``True``.
    """

    return boolean_and(cond_a, cond_b)


@_make_tool
def list_all_company_symbols_tool() -> List[str]:
    """Return a list of every ticker symbol present in the synthetic database.

    Args:
        None

    Returns:
        List of stock-ticker strings.  Mostly a distractor for the agent.
    """

    return list_all_company_symbols()


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    find_company_id_by_symbol_tool,
    get_period_id_tool,
    fetch_high_price_tool,
    fetch_dividend_tool,
    greater_than_tool,
    boolean_and_tool,
    list_all_company_symbols_tool,  # (distractor)
]