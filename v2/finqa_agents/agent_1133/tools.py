import sqlite3
from pathlib import Path
from typing import List

# Default location of the SQLite file created by ``synthetic_db_generator.py``
DB_FILE = Path(__file__).with_name("synthetic_finance.db")


def _connect(db_path: Path = DB_FILE) -> sqlite3.Connection:
    """Internal helper: open a *read-only* SQLite connection."""
    # The URI trick with mode=ro prevents the accidental creation of a new file
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#   TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def list_real_estate_categories(db_path: Path = DB_FILE) -> List[str]:
    """Return a (sorted) list of all category labels stored in the
    *real_estate_investments* table.

    Example output::
        [
            "construction in progress",
            "operating rental properties",
            "total real estate investments",
            ...
        ]
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            "SELECT category FROM real_estate_investments ORDER BY category;"
        )
        return [row[0] for row in cur.fetchall()]


def get_amount_for_real_estate_category(category_name: str, db_path: Path = DB_FILE) -> int:
    """Given the *exact* category label (case-insensitive), return the amount
    recorded for that category (integer, in thousands of USD).

    Raises ``ValueError`` if the category is absent.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            "SELECT amount FROM real_estate_investments WHERE LOWER(category) = LOWER(?);",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category_name}' not found in database.")
        return row[0]


def get_total_real_estate_investments(db_path: Path = DB_FILE) -> int:
    """Convenience helper that returns the *total real estate investments* figure
    from the disclosure (integer, in thousands of USD)."""
    return get_amount_for_real_estate_category("total real estate investments", db_path)


def format_percentage(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """Return *numerator / denominator* as a percentage string rounded to the
    requested number of decimal places.

    Example::
        >>> format_percentage(3, 4)
        '75.0%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100
    fmt = f"{{pct:.{decimal_places}f}}%"
    return fmt.format(pct=pct)
