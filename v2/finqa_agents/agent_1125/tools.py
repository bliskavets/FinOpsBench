import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

DB_FILE = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only (not exposed as a tool)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Path = Path(DB_FILE)) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # Opening in immutable/read-only mode prevents accidental writes.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOLS THAT WILL BE EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def fetch_award_movements(year: int) -> List[Tuple[str, int]]:
    """
    Return *all* award movements for the given year.

    Each row is returned as a tuple:
        (movement_type: str, absolute_shares: int)

    Example:
        >>> fetch_award_movements(2009)
        [('unvested_open', 226210859),
         ('new', 162193923),
         ('cancelled', 51873773),
         ('deleted', 568377),
         ('vested', 148011884),
         ('unvested_close', 187950748)]
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT movement_type, absolute_shares
            FROM award_movements
            WHERE year = ?
            ORDER BY id;  -- Preserve insertion order for readability
            """,
            (year,),
        )
        return [(row[0], row[1]) for row in cur.fetchall()]


def get_movement_shares(year: int, movement_type: str) -> int:
    """
    Return the *absolute* number of shares for the specified movement type
    and year.  If the movement type is not found for that year, 0 is returned.

    Example:
        >>> get_movement_shares(2009, "vested")
        148011884
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT absolute_shares
            FROM award_movements
            WHERE year = ? AND movement_type = ?
            """,
            (year, movement_type),
        )
        row = cur.fetchone()
        return int(row[0]) if row else 0


def fetch_vesting_price(year: int) -> float:
    """
    Return the weighted-average market value per share for vestings in the
    specified year.

    Example:
        >>> fetch_vesting_price(2009)
        3.64
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT price_per_shr FROM vesting_prices WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No vesting price stored for year {year}.")
        return float(row[0])

# ---------------------------------------------------------------------------
# Convenience – demonstrate module usability when executed directly
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # A quick smoke-test printing the key facts for 2009
    movements = fetch_award_movements(2009)
    price = fetch_vesting_price(2009)
    print("Award movements 2009:")
    for m_type, shares in movements:
        print(f"  {m_type:15} {shares:>12,}")
    print(f"Weighted-average vesting price: ${price}")