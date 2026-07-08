import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Basic, *safe* helpers for interacting with the underlying sqlite database.  #
# No raw SQL access is exposed to the outside world – only the curated helper #
# functions below.                                                             #
###############################################################################

def _open_conn():
    """Return a read-only connection to the synthetic finance database."""
    # sqlite supports read-only uri mode using "file:path?mode=ro" syntax
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Public tools – THESE ARE THE ONLY FUNCTIONS THE AGENT WILL BE ALLOWED TO USE #
###############################################################################

def list_all_settlements() -> list[str]:
    """Return the names of all settlements known to the system."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT name FROM settlements ORDER BY id")
        return [row[0] for row in cur.fetchall()]


def get_settlement_id(settlement_name: str) -> Optional[int]:
    """Given a settlement name, return its internal identifier (or None)."""
    with _open_conn() as conn:
        cur = conn.execute(
            "SELECT id FROM settlements WHERE name = ?", (settlement_name,)
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])


def get_total_amount_million(settlement_id: int) -> float:
    """Return the *total* amount (in millions) recorded for the settlement."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_million FROM settlement_elements
            WHERE settlement_id = ? AND LOWER(element_name) = 'total'
            """,
            (settlement_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Total amount not found for settlement id " + str(settlement_id))
        return float(row[0])


def get_element_amount_million(settlement_id: int, element_name: str) -> float:
    """Return the amount (in millions) associated with a particular element."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_million FROM settlement_elements
            WHERE settlement_id = ? AND LOWER(element_name) = LOWER(?)
            """,
            (settlement_id, element_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Element '{element_name}' not found for settlement id {settlement_id}."
            )
        return float(row[0])


def calculate_percentage(part: float, whole: float, decimals: int = 0) -> str:
    """Return the percentage (part / whole) formatted as a string.

    decimals – number of decimal places to round to (default: 0, i.e. whole %)."""
    if whole == 0:
        raise ValueError("Whole must be non-zero to compute percentage.")
    pct = round((part / whole) * 100, decimals)
    # ensure we keep trailing zeros if decimals > 0
    if decimals == 0:
        return f"{int(pct)}%"
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)
