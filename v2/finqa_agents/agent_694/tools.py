import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (not exposed as a tool)                                   
# ---------------------------------------------------------------------------

def _connect_db():
    """Return a *fresh* SQLite connection to the synthetic finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist. Did you run the "
            "synthetic_db_generator.py script?"
        )
    # We keep the connection in *auto-commit* mode; each tool opens & closes
    # its own connection to avoid cross-tool statefulness.
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools                                                               
# ---------------------------------------------------------------------------

def list_hedge_types() -> List[str]:
    """Return all distinct hedge types that exist in the database.

    Example return value::
        ["foreign_currency", "interest_rate"]
    """
    conn = _connect_db()
    try:
        cur = conn.execute("SELECT DISTINCT hedge_type FROM hedge_notional_amounts")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

def get_notional_amount_for_year(hedge_type: str, year: int) -> Tuple[float, str]:
    """Return `(value, unit)` for a specific hedge type and year.

    Parameters
    ----------
    hedge_type : str
        The hedge category as stored in the DB (e.g. ``"foreign_currency"``).
    year : int
        The *as-of* year (e.g. ``2012``).
    """
    conn = _connect_db()
    try:
        cur = conn.execute(
            """
            SELECT notional_value, unit
            FROM   hedge_notional_amounts
            WHERE  hedge_type = ? AND as_of_year = ?
            """,
            (hedge_type, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No notional found for type='{hedge_type}', year={year}")
        return row[0], row[1]
    finally:
        conn.close()

def convert_to_billions(value: float, unit: str) -> float:
    """Convert *value* expressed in *unit* ("billion" or "million") to billions."""
    unit_normalised = unit.lower().strip()
    if unit_normalised == "billion":
        return value
    if unit_normalised == "million":
        return value / 1_000.0
    raise ValueError(f"Unsupported unit: {unit}")
