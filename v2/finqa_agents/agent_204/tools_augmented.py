"""tools_augmented.py
---------------------------------------------------------------------
A richer collection of tools that operate on the augmented synthetic
finance database generated in *synthetic_db_generator_augmented.py*.
---------------------------------------------------------------------
All functions are thin wrappers around SQL queries or very small pieces
of deterministic business-logic.  There is **no** direct raw SQL access
exposed to the agent; instead it must rely on these abstractions.  The
correct answer to the test-set question can be reached – but only by
chaining together several of the tools defined below.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------

# Default path assumes the database already exists in the same folder as
# this file.  The path can be overridden by passing a different value to
# the *db_path* argument of each function.
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


# ------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ------------------------------------------------------------------

def _get_connection(db_path: Path = DEFAULT_DB_PATH):
    """Return a new SQLite connection object."""
    return sqlite3.connect(db_path)


# ------------------------------------------------------------------
# Public tools
# ------------------------------------------------------------------

def list_fiscal_years(db_path: Path = DEFAULT_DB_PATH) -> List[int]:
    """Return an ordered list of fiscal years present in the database."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM fiscal_years ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_repurchase_reserve_balance(year: int, *, balance_type: str = "end", db_path: Path = DEFAULT_DB_PATH) -> int:
    """Fetch the repurchase-reserve balance for a given fiscal *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2009).
    balance_type : str, optional
        Either "begin" or "end".  Defaults to "end" because most
        external analyses focus on year-end balances.
    db_path : Path, optional
        Path to the SQLite database (primarily useful for testing).

    Returns
    -------
    int
        Balance in **millions** of dollars.
    """
    if balance_type not in {"begin", "end"}:
        raise ValueError("balance_type must be either 'begin' or 'end'.")

    column = "balance_begin" if balance_type == "begin" else "balance_end"

    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        f"SELECT {column} FROM repurchase_reserve_summary WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No repurchase-reserve data found for year {year}.")
    return row[0]


def get_repurchase_reserve_components(year: int, db_path: Path = DEFAULT_DB_PATH) -> List[Tuple[str, int]]:
    """Return a breakdown of the *movements* in the repurchase reserve.

    Though not strictly required for the headline question, this tool can
    serve to distract or to enable deeper reconciliations.

    Returns
    -------
    List of tuples where each tuple contains *(component_type, amount)*.
    Amounts are in **millions** of dollars.  Negative numbers represent
    downward movements (e.g. utilisations).
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT component_type, amount
        FROM repurchase_reserve_components
        WHERE year = ?
        ORDER BY component_type
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows]


def get_warranty_reserve_balance_end(year: int, db_path: Path = DEFAULT_DB_PATH) -> int:
    """Return the year-end *warranty* reserve balance (a distractor metric)."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_end FROM warranty_reserve_summary WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No warranty-reserve data found for year {year}.")
    return row[0]


def compute_difference(value_later: int, value_earlier: int) -> int:
    """Return the absolute change between two integer values.

    This simple arithmetic tool forces the agent to combine *data-retrieval*
    tools with a *calculation* tool instead of receiving the final answer
    in one hop.
    """
    return value_later - value_earlier
