import sqlite3
from typing import Optional

# Path to the SQLite database created by `synthetic_db_generator.py`.
# If you want to use a different file name, adjust this constant or
# provide the path explicitly when calling the tools.
DB_PATH = "synthetic_finance.db"


def _fetch_value(category: str, db_path: Optional[str] = None) -> float:
    """Internal helper that fetches `value_2015` for a given category.

    Parameters
    ----------
    category : str
        The category name as stored in the table (case-insensitive match).
    db_path : str, optional
        Path to the SQLite DB.  Defaults to ``synthetic_finance.db``.

    Returns
    -------
    float
        The AUM value (in millions of USD) for 31-Dec-2015.
    """
    path = db_path or DB_PATH
    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_2015 FROM asset_aum
            WHERE LOWER(category) = LOWER(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category}' not found in database {path!r}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------


def get_aum_2015_for_category(category: str, db_path: Optional[str] = None) -> float:
    """Return the 2015 year-end AUM (in millions USD) for the requested category.

    Example usage (human):
        «How much AUM did 'asset allocation and balanced' hold at the end of 2015?»
    """
    return _fetch_value(category, db_path)


def get_multi_asset_total_2015(db_path: Optional[str] = None) -> float:
    """Return the total multi-asset AUM at year-end 2015 (in millions USD)."""
    return _fetch_value("multi-asset", db_path)


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Compute *part / whole* as a percentage string rounded to the given precision.

    The function deliberately returns the result as a formatted string so that
    an agent can directly surface it as an answer without additional work.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a zero denominator.")
    percentage = (part / whole) * 100
    return f"{percentage:.{precision}f}%"