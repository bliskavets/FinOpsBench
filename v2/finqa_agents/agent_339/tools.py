import sqlite3
from pathlib import Path
from typing import List, Dict

DB_PATH = Path("synthetic_finance.db")  # default location created by synthetic_db_generator.py


def _get_connection():
    """Internal helper to open a read-only connection to the finance DB."""
    # Using uri mode so we can open read-only. Falls back to normal if that fails.
    try:
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        # If DB does not exist yet or platform does not allow RO mode, open normal.
        return sqlite3.connect(DB_PATH)


def list_marketable_security_categories() -> List[str]:
    """
    Returns a list with the names of all distinct marketable-security categories
    available in the database (e.g. "under 1 year (current)", "equity securities").
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT category FROM MarketableSecurities ORDER BY id")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_security_cost(category: str) -> float:
    """
    Given a marketable-security category name, return its historical cost (in millions).
    Example:
        >>> get_security_cost("equity securities")  # -> 0.3
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT cost_millions FROM MarketableSecurities WHERE category = ?",
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category: {category}")
    return float(row[0])


def get_security_fair_value(category: str) -> float:
    """
    Given a marketable-security category name, return its current fair value (in millions).
    Example:
        >>> get_security_fair_value("equity securities")  # -> 3.5
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT fair_value_millions FROM MarketableSecurities WHERE category = ?",
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category: {category}")
    return float(row[0])