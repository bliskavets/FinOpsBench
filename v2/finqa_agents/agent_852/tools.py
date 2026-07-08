import sqlite3
from typing import Optional

_DB_PATH_DEFAULT = "synthetic_finance.db"


def _connect(db_path: str = _DB_PATH_DEFAULT) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # `uri=True` lets us open the database in read-only mode which is safer for tools.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_average_investment_security_amount(year: int, category: str, db_path: str = _DB_PATH_DEFAULT) -> Optional[int]:
    """Return the *average* amount (in millions of USD) for the given
    investment-security *category* and *year*.

    Parameters
    ----------
    year : int
        The calendar year of interest (e.g., 2017).
    category : str
        Either "AFS" (available-for-sale) or "HTM" (held-to-maturity).
    db_path : str, optional
        Path to the SQLite database. Defaults to the synthetic DB generated
        by `synthetic_db_generator.py`.

    Returns
    -------
    int or None
        The amount expressed in millions of USD, or ``None`` if no record is
        found (which allows the caller to handle missing information).
    """
    category = category.upper()
    if category not in {"AFS", "HTM"}:
        raise ValueError("category must be either 'AFS' or 'HTM'")

    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM investment_securities_average
            WHERE year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def is_first_number_greater(value1: int, value2: int) -> bool:
    """Utility tool to compare two numeric values.

    Returns ``True`` if *value1* is strictly greater than *value2*; otherwise
    returns ``False``.
    """
    return value1 > value2
