import sqlite3
from typing import List, Tuple
from pathlib import Path

# Default database file name created by synthetic_db_generator.py
_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' was not found. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Exposed tools for the agent
# ---------------------------------------------------------------------------

def list_all_senior_notes() -> List[str]:
    """Return descriptions of every senior note in the database.

    The result helps to discover the exact wording stored for each note before
    looking up numeric amounts with a more specific tool.
    """
    rows = _query_db("SELECT description FROM senior_notes")
    return [r[0] for r in rows]


def get_principal_amount_by_year(year: int) -> float:
    """Return the principal amount (in millions USD) for the floating-rate senior
    note maturing in the given year.

    Only the records whose description *contains* both the provided year and the
    phrase 'Floating rate' are considered. If multiple records match, their
    amounts are summed.
    """
    query = (
        """
        SELECT principal_amount_millions
        FROM senior_notes
        WHERE description LIKE '%' || ? || '%' AND description LIKE '%Floating rate%'
        """
    )
    rows = _query_db(query, (str(year),))
    if not rows:
        raise ValueError(f"No floating-rate notes found for year {year}.")
    # If more than one row matches, add them (defensive – not expected here).
    return sum(r[0] for r in rows)


def calculate_ratio(numerator: float, denominator: float, round_to: int = 2) -> float:
    """Return the ratio numerator / denominator rounded to the specified decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator for ratio calculation is zero.")
    ratio = numerator / denominator
    return round(ratio, round_to)
