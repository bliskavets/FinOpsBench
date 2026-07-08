import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # Default location created by the generator

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# A collection of thin, well-documented wrappers around the underlying SQLite
# database created by `synthetic_db_generator.py`.  Each function exposes a
# single, narrowly-scoped piece of data so that an agent must combine several
# tool calls (multi-hop reasoning) to arrive at the final answer.
# ---------------------------------------------------------------------------


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to fetch a single scalar (float) from the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------- Public Tools ---------------------------------


def list_equity_investments_for_year(year: int) -> List[str]:
    """
    Return a list with the names of all equity investments that have a disclosure
    row for the specified year.
    """
    query = "SELECT name FROM equity_investments WHERE year = ? ORDER BY name;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        return [row[0] for row in cur.fetchall()]


def get_cost_basis_millions(investment_name: str, year: int) -> Optional[float]:
    """
    Retrieve the disclosed cost basis (in millions of currency units) for the
    provided investment and year.  Returns None if the record is not found.
    """
    query = (
        "SELECT cost_basis_millions FROM equity_investments "
        "WHERE lower(trim(name)) = lower(trim(?)) AND year = ?;"
    )
    return _fetch_single_value(query, (investment_name, year))


def get_fair_value_millions(investment_name: str, year: int) -> Optional[float]:
    """
    Retrieve the disclosed fair value (in millions) for the provided investment
    and year.  Returns None if the record is not found.
    """
    query = (
        "SELECT fair_value_millions FROM equity_investments "
        "WHERE lower(trim(name)) = lower(trim(?)) AND year = ?;"
    )
    return _fetch_single_value(query, (investment_name, year))
