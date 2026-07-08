import sqlite3
from pathlib import Path
from typing import Dict

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal, not exposed as a tool. Opens a read-only SQLite connection
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a new SQLite connection to the synthetic finance DB (read-only)."""
    # URI mode with immutable=1 opens the file read-only (safer for agents)
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------


def get_revenue_for_category(year: int, category_name: str) -> float:
    """
    Return the amount (in millions of USD) recognised for the given
    category in the specified year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2013).
    category_name : str
        The revenue line item, e.g. "debt securities and loans" or
        "total net revenues".
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT r.amount_millions
            FROM revenues r
            JOIN categories c ON c.id = r.category_id
            WHERE r.year = ? AND LOWER(c.name) = LOWER(?)
            """,
            (year, category_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No revenue record found for year {year} and category '{category_name}'."
            )
        return float(row[0])


def list_categories_for_year(year: int) -> Dict[str, float]:
    """
    Return a mapping {category_name: amount_in_millions} for all revenue
    categories that have data recorded in the given year.

    Useful when an agent first wants to explore what categories are
    available before picking a particular one.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name, r.amount_millions
            FROM revenues r
            JOIN categories c ON c.id = r.category_id
            WHERE r.year = ?
            """,
            (year,),
        )
        return {name: float(amount) for name, amount in cur.fetchall()}


__all__ = [
    "get_revenue_for_category",
    "list_categories_for_year",
]