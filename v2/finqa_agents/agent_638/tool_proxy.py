from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain helpers as **smolagents** compatible
callable tools so that `agent_runner.py` (or any other client) can import the
``TOOLS`` list and run an LLM agent against them.

Only thin wrappers are created – all substantive logic lives in
``tools_augmented.py``.  Each wrapper is decorated with
``@smolagents.tools.tool`` so the *smolagents* runtime can discover the
signature and docstring automatically.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers (real implementations) -----------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    search_instrument_names,
    get_amount_for_instrument_year,
    sum_category_payments,
    get_fx_rate,
    compute_ratio,
)

###############################################################################
# Thin wrappers exposed to the agent                                          #
###############################################################################


@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return the names of **every** instrument stored in the database."""

    return list_all_instruments()


@_make_tool
def search_instrument_names_tool(keyword: str) -> List[str]:
    """Perform a case-insensitive substring search over instrument names.

    Args:
        keyword: Sub-string to match (e.g. ``"dealer"``).
    Returns:
        Alphabetically sorted list of matching instrument names.
    """

    return search_instrument_names(keyword)


@_make_tool
def get_amount_for_instrument_year_tool(instrument_name: str, fiscal_year: int) -> float:
    """Look up the amount (in millions) *due* for a given instrument & year.

    Args:
        instrument_name: Exact instrument label (case-insensitive).
        fiscal_year: Four-digit fiscal year (e.g. ``2006``).
    Returns:
        Amount in millions of the stored currency (usually USD).
    """

    return get_amount_for_instrument_year(instrument_name, fiscal_year)


@_make_tool
def sum_category_payments_tool(category: str, fiscal_year: int) -> float:
    """Sum, in USD millions, of **all** instruments within a category+year.

    Args:
        category: Category label, e.g. ``"long-term debt"``.
        fiscal_year: Four-digit fiscal year.
    Returns:
        Total amount in millions of USD (rows in other currencies are skipped).
    """

    return sum_category_payments(category, fiscal_year)


@_make_tool
def get_fx_rate_tool(date_iso: str, from_ccy: str, to_ccy: str) -> float:
    """Retrieve the FX rate for *from_ccy → to_ccy* on the given ISO date.

    Args:
        date_iso: Date in ``YYYY-MM-DD`` format.
        from_ccy: ISO 3-letter source currency code.
        to_ccy: ISO 3-letter target currency code.
    Returns:
        Units of ``to_ccy`` per one unit of ``from_ccy``.
    """

    return get_fx_rate(date_iso, from_ccy, to_ccy)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, digits: int = 2) -> float:
    """Divide two numbers and round to the requested decimal places.

    Args:
        numerator: Value to be divided.
        denominator: Value to divide by (*must not be zero*).
        digits: Decimal places for rounding (default 2).
    Returns:
        Rounded ratio ``numerator / denominator``.
    """

    return compute_ratio(numerator, denominator, digits)


###############################################################################
# Public export expected by *agent_runner.py* ---------------------------------
###############################################################################

TOOLS = [
    list_all_instruments_tool,
    search_instrument_names_tool,
    get_amount_for_instrument_year_tool,
    sum_category_payments_tool,
    get_fx_rate_tool,
    compute_ratio_tool,
]
