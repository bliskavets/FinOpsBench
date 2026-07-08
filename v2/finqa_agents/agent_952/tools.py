import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator


def _query_db(query: str, params: tuple) -> List[tuple]:
    """Internal helper to run a read-only query against the synthetic DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_financial_categories() -> List[str]:
    """Return a list of distinct financial statement categories available in the database.

    Example: ["interest and dividend income", "total other income and expense", ...]
    """
    rows = _query_db("SELECT DISTINCT category FROM financials ORDER BY category;", tuple())
    return [r[0] for r in rows]


def get_amount_for_category_year(category: str, year: int) -> Union[float, None]:
    """Retrieve the numeric amount for a given category and year.

    Args:
        category: Exact category name, case–insensitive match is applied internally.
        year: Four-digit year (e.g. 2011)

    Returns:
        The amount as a float. If no record exists, returns None.
    """
    rows = _query_db(
        """
        SELECT amount FROM financials
        WHERE lower(category) = lower(?) AND year = ?
        LIMIT 1;
        """,
        (category, year),
    )
    return rows[0][0] if rows else None
