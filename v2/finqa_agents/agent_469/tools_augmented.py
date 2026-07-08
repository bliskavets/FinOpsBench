import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – strictly for intra-module use)     
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a live connection to the *augmented* synthetic finance DB.
    The database must have been generated beforehand via
    ``synthetic_db_generator_augmented.py``.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic database does not exist – run the generator first."
        )
    # `detect_types` enables returning floats as float instead of str
    return sqlite3.connect(_DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)


# ---------------------------------------------------------------------------
# Public tools – these are visible to the language-model agent               
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years that exist in the *years* table, sorted ASC."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM years ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def get_movements_for_year(year: int) -> List[Dict]:
    """Return *all* warranty-reserve movements for the requested *year*.

    The list is ordered by the *sequence* column so that callers can, if they
    wish, replay the movements in chronological order.

    Each list element is a ``dict`` with keys: ``sequence``, ``movement_type``,
    ``amount``.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sequence, movement_type, amount
            FROM   warranty_reserve_movements
            WHERE  year = ?
            ORDER BY sequence
            """,
            (year,),
        )
        rows = cur.fetchall()

    return [
        {"sequence": r[0], "movement_type": r[1], "amount": float(r[2])}
        for r in rows
    ]


def filter_movements_by_type(
    movements: List[Dict], movement_type: str
) -> List[float]:
    """Utility helper to extract the ``amount`` values for the desired
    *movement_type* from a list previously obtained via
    :pyfunc:`get_movements_for_year`.

    This is deliberately provided as a *separate* tool so that an agent must
    perform at least two hops to obtain, e.g., the year-end balance.
    """
    return [mv["amount"] for mv in movements if mv["movement_type"] == movement_type]


def calculate_absolute_change(old_value: float, new_value: float) -> float:
    """Return *new_value − old_value* (plain arithmetic difference)."""
    return new_value - old_value


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*.

    The result is *not* rounded and is expressed as a plain number, i.e. 42.0
    means 42 %. Raises ``ZeroDivisionError`` if *old_value* is 0.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distraction / supplementary information tools (not needed for the answer)  
# ---------------------------------------------------------------------------

def list_product_lines() -> List[str]:
    """Return names of all product lines tracked in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM product_lines ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def get_total_claims_for_product_line_year(product_line: str, year: int) -> Optional[float]:
    """Return the *total* monetary amount of warranty claims in *year* that are
    linked to the specified *product_line*. If the combination is absent,
    ``None`` is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(wcd.amount)
            FROM   warranty_claim_detail AS wcd
            JOIN   product_lines        AS pl ON pl.id = wcd.product_line_id
            WHERE  pl.name = ? AND wcd.year = ?
            """,
            (product_line, year),
        )
        row = cur.fetchone()
    return None if row is None or row[0] is None else float(row[0])


def count_unresolved_claims(year: int) -> int:
    """Return how many warranty claims *remain unresolved* for the given year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM warranty_claim_detail WHERE year = ? AND resolved = 0",
            (year,),
        )
        return int(cur.fetchone()[0])
