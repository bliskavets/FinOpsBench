from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented finance-domain helpers as OpenAI *function-calling*
(smoolagents) tools so that they can be consumed by **agent_runner.py**.

Key points
──────────
1. The underlying sqlite database must exist with the *augmented* schema –
   we create / refresh it on import so that every wrapped helper works.
2. Each low-level helper from ``tools_augmented.py`` is wrapped with the
   ``@tool`` decorator provided by *smolagents*; the wrapper’s *signature*
   and *docstring* are crafted so that an unambiguous JSON schema can be
   derived automatically by smolagents / OpenAI.
3. The wrapped callables are collected in the public ``TOOLS`` list that is
   imported by **agent_runner.py**.
"""

from pathlib import Path
import sqlite3
from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1. Make sure the augmented sqlite DB exists and has the expected schema.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db

_DB_PATH = Path("synthetic_finance.db")


def _ensure_augmented_db() -> None:
    """Create *synthetic_finance.db* with the augmented schema if needed."""
    if not _DB_PATH.exists():
        build_augmented_db(_DB_PATH)
        return

    # DB exists – verify that a table only present in the augmented version
    # (``companies``) is available.  If not, rebuild from scratch.
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='companies';"
        )
        if cur.fetchone() is None:
            build_augmented_db(_DB_PATH)


_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 2. Import the domain helpers that directly talk to the database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_company_id,
    fetch_annual_rental_expense,
    fetch_future_split_commitments,
    aggregate_commitments_thousands,
    convert_thousands_to_millions,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# 3. Wrap helpers with @tool.  When a parameter is a *list*, we must specify
#    the *item* schema so that OpenAI will accept it.  The simplest approach
#    is to pass lists of *dicts* instead of tuples – this yields a clear and
#    fully-specified JSON schema.
# ---------------------------------------------------------------------------


@_make_tool
def fetch_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: Exact legal name as stored in the database
            (e.g. "Analog Devices, Inc.").

    Returns:
        Integer ``company_id``.
    """
    return fetch_company_id(company_name)


@_make_tool
def fetch_annual_rental_expense_tool(company_id: int, fiscal_year: int) -> float:
    """Retrieve the company’s total rental expense for a given fiscal year.

    Args:
        company_id: Identifier obtained from ``fetch_company_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2019).

    Returns:
        Rental expense in **millions** of U.S. dollars.
    """
    return fetch_annual_rental_expense(company_id, fiscal_year)


@_make_tool
def fetch_future_split_commitments_tool(company_id: int, fiscal_year: int) -> List[Dict]:
    """Return future lease commitments broken down by lease type.

    Args:
        company_id: Company identifier.
        fiscal_year: Future fiscal year for which commitments are disclosed
            (e.g. 2020).

    Returns:
        A list of dictionaries – each with keys:
            • ``lease_type`` (str)
            • ``amount_thousands`` (int) – commitment in **thousands** USD
    """
    rows = fetch_future_split_commitments(company_id, fiscal_year)
    return [
        {"lease_type": lease_type, "amount_thousands": amount}
        for lease_type, amount in rows
    ]


@_make_tool
def aggregate_commitments_thousands_tool(rows: List[Dict]) -> int:
    """Aggregate individual lease-type rows into a single commitment figure.

    Args:
        rows: Output from ``fetch_future_split_commitments_tool`` – a list of
            dicts each containing an ``amount_thousands`` key.

    Returns:
        Total commitment for the year, in **thousands** of USD.
    """
    pseudo_rows = [("_", int(r["amount_thousands"])) for r in rows]
    return aggregate_commitments_thousands(pseudo_rows)


@_make_tool
def convert_thousands_to_millions_tool(amount_thousands: int) -> float:
    """Convert a dollar amount from thousands to millions.

    Args:
        amount_thousands: Amount expressed in thousands of USD.

    Returns:
        The same amount expressed in millions (float).
    """
    return convert_thousands_to_millions(amount_thousands)


@_make_tool
def calculate_percentage_change_tool(base: float, new: float) -> float:
    """Calculate the percentage change from *base* to *new*.

    Args:
        base: Older (baseline) value.
        new:  Newer value to compare against *base*.

    Returns:
        Percentage change. Positive → increase, negative → decrease.
    """
    return calculate_percentage_change(base, new)


# ---------------------------------------------------------------------------
# 4. Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    fetch_company_id_tool,
    fetch_annual_rental_expense_tool,
    fetch_future_split_commitments_tool,
    aggregate_commitments_thousands_tool,
    convert_thousands_to_millions_tool,
    calculate_percentage_change_tool,
]
