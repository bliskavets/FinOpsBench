"""tools_augmented.py
Augmented toolset for interacting with the synthetic_finance.db database created
by synthetic_db_generator_augmented.py.

The schema is intentionally split across two tables to make the retrieval path
less direct:

    debt_instruments(instrument_id PK, description, rate_type, issue_date,
                     maturity_date, currency)

    debt_amounts(instrument_id PK FK->debt_instruments, principal_millions)

Each exposed function constitutes an individual *tool* that an LLM‐agent can
invoke.  The helper `_run_query` is **not** exposed.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (NOT a tool)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple | List = ()) -> List[Tuple]:
    """Execute a read-only SQL query against the synthetic DB and return rows."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Did you run the generator?"
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------


def list_instruments_by_rate(rate_type: str) -> List[Tuple[int, str]]:
    """Return (instrument_id, description) for all instruments of a given rate type.

    Example: list_instruments_by_rate("Floating")
    """
    rows = _run_query(
        """
        SELECT instrument_id, description
        FROM debt_instruments
        WHERE rate_type = ?
        ORDER BY instrument_id
        """,
        (rate_type,),
    )
    return [(int(r[0]), r[1]) for r in rows]


def get_instrument_ids_by_maturity_year(year: int, rate_type: Optional[str] = None) -> List[int]:
    """Retrieve instrument IDs maturing in *year*. Optionally filter by rate type."""
    sql = (
        "SELECT instrument_id FROM debt_instruments "
        "WHERE substr(maturity_date, 1, 4) = ?"
    )
    params: List[str | int] = [str(year)]
    if rate_type is not None:
        sql += " AND rate_type = ?"
        params.append(rate_type)
    rows = _run_query(sql, tuple(params))
    return [int(r[0]) for r in rows]


def get_description(instrument_id: int) -> str:
    """Return human-readable description for the given instrument ID."""
    rows = _run_query(
        "SELECT description FROM debt_instruments WHERE instrument_id = ?",
        (instrument_id,),
    )
    if not rows:
        raise ValueError(f"Instrument ID {instrument_id} not found.")
    return rows[0][0]


def get_principal_amount(instrument_id: int) -> float:
    """Return principal amount (millions USD) for the given instrument ID."""
    rows = _run_query(
        "SELECT principal_millions FROM debt_amounts WHERE instrument_id = ?",
        (instrument_id,),
    )
    if not rows:
        raise ValueError(f"Principal amount for instrument ID {instrument_id} not found.")
    return float(rows[0][0])


def sum_principal_amounts(instrument_ids: List[int]) -> float:
    """Return cumulative principal for a collection of instrument IDs."""
    return sum(get_principal_amount(i) for i in instrument_ids)


def calculate_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Utility tool to compute *numerator / denominator* rounded to *decimals*."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing ratio.")
    return round(numerator / denominator, decimals)

# ---------------------------------------------------------------------------
# Potential distractor / supplementary tools
# ---------------------------------------------------------------------------


def list_all_maturities() -> List[str]:
    """Return all distinct maturity years present in the database (as strings)."""
    rows = _run_query(
        "SELECT DISTINCT substr(maturity_date,1,4) AS yr FROM debt_instruments ORDER BY yr"
    )
    return [r[0] for r in rows]


def get_total_principal_by_rate(rate_type: str) -> float:
    """Return aggregated principal amount for *all* instruments of a rate type.
    (This information is not directly required to answer the task but may tempt
    an agent to follow an unproductive path.)"""
    rows = _run_query(
        """
        SELECT SUM(principal_millions)
        FROM debt_amounts
        WHERE instrument_id IN (
            SELECT instrument_id FROM debt_instruments WHERE rate_type = ?
        )
        """,
        (rate_type,),
    )
    return float(rows[0][0] or 0.0)