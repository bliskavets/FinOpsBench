"""tools_augmented.py
========================
High-level tool abstractions for the *augmented* synthetic environment.  Each
public function in this file can be called by the agent through the
`smolagents` Tool interface.

The database file is created by `synthetic_db_generator_augmented.py` and is
expected to live in the same directory as this script under the name
`synthetic_env_augmented.db`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

###############################################################################
# Location of the augmented SQLite database
###############################################################################

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helper (NOT exposed as a tool)
###############################################################################

def _fetch_one(query: str, params: tuple) -> Any:
    """Run *query* (with *params*) and return the first column of the first row.

    Raises
    ------
    ValueError
        If the query returns no rows.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Query returned no rows for parameters {params}")
    return row[0]

###############################################################################
# Core tools – sufficient to derive the correct answer via >1 hops
###############################################################################

def get_standard_sensitivity_libor_shift() -> int:
    """Return the LIBOR shift (in basis points) that the company routinely uses
    for interest-expense *sensitivity* disclosures in its SEC filings.

    Historically, the company reports the impact of a ±100-basis-point move,
    so this tool returns **100**.
    """
    # The value is deterministic and derives from disclosure conventions.
    return 100


def get_annual_interest_expense_impact(year: int, shift_bp: int) -> float:
    """Return how much the company's *annual* interest expense would change
    (in millions of USD) **for the given fiscal *year*** if 3-month LIBOR were
    to move by *shift_bp* basis points.

    Parameters
    ----------
    year
        Fiscal year (e.g., 2009).
    shift_bp
        Magnitude of the LIBOR move in basis points (e.g., 100).

    Returns
    -------
    float
        Change in interest expense (USD, *millions*).
    """
    query = (
        "SELECT impact_millions "
        "FROM interest_expense_impact "
        "WHERE fiscal_year = ? AND shift_bp = ?"
    )
    return float(_fetch_one(query, (year, shift_bp)))


def convert_millions_to_ten_thousand_units(amount_millions: float) -> int:
    """Convert an amount expressed in *millions* of dollars to the dataset's
    unit of measurement, namely **tens of thousands of dollars**.

    Example
    -------
    >>> convert_millions_to_ten_thousand_units(3.8)
    380
    """
    return int(round(amount_millions * 100))

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal plan
###############################################################################

def list_libor_shift_narratives() -> Dict[int, str]:
    """Return a mapping from `shift_bp` values to their human-readable narrative.

    Provided to tempt agents into extra (unnecessary) steps.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT shift_bp, narrative FROM libor_shift_basis ORDER BY shift_bp")
    mapping = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return mapping


def list_fx_currencies() -> List[str]:
    """Return the ISO currency codes present in *fx_currencies* table.

    Completely irrelevant to the interest-expense task but adds noise.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT code FROM fx_currencies ORDER BY code")
    codes = [row[0] for row in cur.fetchall()]
    conn.close()
    return codes


def get_fx_forward_contracts_for_currency(currency_code: str) -> List[dict]:
    """Return a list of forward FX contracts for the specified currency.

    Each contract is represented as a dict with keys:
    ``contract_id, notional_usd, settlement_date, fair_value_usd``.

    This tool is a decoy; it is *not* needed for the final answer.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT contract_id, notional_usd, settlement_date, fair_value_usd
        FROM fx_forward_contracts
        WHERE currency_code = ?
        ORDER BY contract_id
        """,
        (currency_code,),
    )
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "contract_id": row[0],
            "notional_usd": row[1],
            "settlement_date": row[2],
            "fair_value_usd": row[3],
        }
        for row in rows
    ]
