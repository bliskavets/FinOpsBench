from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with Hugging-Face *smolagents*

This module exposes the domain-specific helper functions defined in
`tools_augmented.py` as smolagents-compatible *tools*.  The list of wrapped
callables is exported as ``TOOLS`` and imported by `agent_runner.py`.

On import we also make sure that the underlying SQLite database (used by all
functions in *tools_augmented*) exists and contains the expected schema.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import sqlite3

# ---------------------------------------------------------------------------
# 1️⃣  Guarantee the synthetic database is present **before** any tool calls.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_schema as _build_augmented_db

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

def _ensure_fresh_augmented_db() -> None:
    """(Re)create the augmented SQLite DB used by every tool.

    The routine is idempotent – it drops any existing tables and recreates
    them so the schema always matches expectations.  Must be called *before*
    the first read-only connection is opened by the business-logic helpers.
    """
    conn = sqlite3.connect(str(_DB_PATH))  # RW connection; file created if absent
    try:
        _build_augmented_db(conn)
    finally:
        conn.close()

# Execute immediately so subsequent imports are safe
_ensure_fresh_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import business-logic helpers to be wrapped.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_value,
    get_share_count,
    get_standard_sensitivity_libor_shift,
    get_annual_interest_expense_impact,
    convert_millions_to_ten_thousand_units,
    list_libor_shift_narratives,
    list_fx_currencies,
    get_fx_forward_contracts_for_currency,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap each helper with the @_make_tool decorator provided by smolagents.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
#                              CORE FINANCE TOOLS                             #
###############################################################################

@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Return the value of a financial *metric* for a specified fiscal year.

    Args:
        metric_name: Canonical metric identifier (e.g. ``"diluted_eps"``,
            ``"revenue"``).
        year: Four-digit fiscal year (e.g. ``2008``).

    Returns:
        The numeric value associated with *metric_name* for the given *year*.
    """
    return get_metric_value(metric_name, year)


@_make_tool
def get_share_count_tool(class_name: str, year: int, share_type: str = "basic") -> float:
    """Return the weighted-average share count (in millions) for a class/year.

    Args:
        class_name: Share-class name – typically ``"common"`` or ``"preferred"``.
        year: Fiscal year for which the figure is requested.
        share_type: Either ``"basic"`` or ``"diluted"``.  Defaults to
            ``"basic"``.

    Returns:
        Share count expressed in **millions** of shares.
    """
    return get_share_count(class_name, year, share_type)

###############################################################################
#                             DECOY / EXTRA TOOLS                             #
###############################################################################

@_make_tool
def get_standard_sensitivity_libor_shift_tool() -> int:
    """Return the basis-point shift used in the company’s LIBOR sensitivity.

    Returns:
        The standard parallel shift (basis points) applied in interest-rate
        sensitivity analyses.  Historically this is **100**.
    """
    return get_standard_sensitivity_libor_shift()


@_make_tool
def get_annual_interest_expense_impact_tool(year: int, shift_bp: int) -> float:
    """Return the change in annual interest expense (millions) for a LIBOR move.

    Args:
        year: Fiscal year considered (e.g. ``2009``).
        shift_bp: Magnitude of the hypothetical LIBOR move (basis points).

    Returns:
        Estimated change in interest expense (USD millions).
    """
    return get_annual_interest_expense_impact(year, shift_bp)


@_make_tool
def convert_millions_to_ten_thousand_units_tool(amount_millions: float) -> int:
    """Convert an amount expressed in millions of dollars to tens-of-thousands.

    Args:
        amount_millions: Amount in **millions** of USD.

    Returns:
        Equivalent amount expressed in units of 10 000 USD (rounded).
    """
    return convert_millions_to_ten_thousand_units(amount_millions)


@_make_tool
def list_libor_shift_narratives_tool() -> Dict[int, str]:
    """Return boiler-plate narratives for ±LIBOR shift disclosures.

    Returns:
        Mapping of shift (basis points) ➜ narrative string.
    """
    return list_libor_shift_narratives()


@_make_tool
def list_fx_currencies_tool() -> List[str]:
    """List ISO currency codes present in the dummy FX table.

    Returns:
        A list of 3-letter ISO currency codes.
    """
    return list_fx_currencies()


@_make_tool
def get_fx_forward_contracts_for_currency_tool(currency_code: str) -> List[Dict[str, Any]]:
    """Return fabricated FX-forward contracts for the specified currency.

    Args:
        currency_code: ISO currency code (e.g. ``"USD"``).

    Returns:
        A list of dicts, each representing a forward contract.
    """
    return get_fx_forward_contracts_for_currency(currency_code)

# ---------------------------------------------------------------------------
# 4️⃣  Aggregate the wrapped callables in the order expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    # Essential tools required to solve the question
    get_metric_value_tool,
    get_share_count_tool,
    # Additional / distracting tools (harmless, may be invoked by the LLM)
    get_standard_sensitivity_libor_shift_tool,
    get_annual_interest_expense_impact_tool,
    convert_millions_to_ten_thousand_units_tool,
    list_libor_shift_narratives_tool,
    list_fx_currencies_tool,
    get_fx_forward_contracts_for_currency_tool,
]
