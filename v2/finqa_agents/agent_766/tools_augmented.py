import sqlite3
from typing import List, Any

"""
Extended set of helper functions ("tools") built on top of the **augmented**
SQLite database produced by *synthetic_db_generator_augmented.py*.

Each public function exposes a single, well-defined capability that an agent
can chain together in multiple hops to derive higher-level insights.  No direct
SQL access is granted to the agent.
"""

DATABASE_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _execute_query(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query against the SQLite DB and return *all* rows."""
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically sorted list of company names present in the DB."""
    rows = _execute_query("SELECT name FROM companies ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_available_years_for_company(company: str) -> List[int]:
    """List the distinct years for which *any* rental expense data exists for
    the specified company, sorted in descending order (latest first)."""
    sql = (
        """
        SELECT DISTINCT y.year
        FROM rental_expenses re
        JOIN companies c  ON c.id  = re.company_id
        JOIN years     y  ON y.id  = re.year_id
        WHERE c.name = ?
        ORDER BY y.year DESC;"""
    )
    rows = _execute_query(sql, (company,))
    return [int(r[0]) for r in rows]


def list_rental_categories_for_company(company: str) -> List[str]:
    """Return all rental expense category names that appear for *company*."""
    sql = (
        """
        SELECT DISTINCT rc.name
        FROM rental_expenses re
        JOIN companies         c  ON c.id  = re.company_id
        JOIN rental_categories rc ON rc.id = re.category_id
        WHERE c.name = ?
        ORDER BY rc.name ASC;"""
    )
    rows = _execute_query(sql, (company,))
    return [r[0] for r in rows]


def get_rental_amount(company: str, category: str, year: int) -> float:
    """Retrieve the rental *amount* (in millions) for the given triplet.

    Raises ValueError if no matching row exists.
    """
    sql = (
        """
        SELECT re.amount
        FROM rental_expenses re
        JOIN companies         c  ON c.id  = re.company_id
        JOIN rental_categories rc ON rc.id = re.category_id
        JOIN years            y   ON y.id  = re.year_id
        WHERE c.name = ? AND rc.name = ? AND y.year = ?;
        """
    )
    rows = _execute_query(sql, (company, category, year))
    if not rows:
        raise ValueError(
            f"No rental amount found for company={company!r}, category={category!r}, year={year}."
        )
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Distraction / non-essential helpers (noise)
# ---------------------------------------------------------------------------

def get_random_financial_quote() -> str:
    """Return an inspirational (but irrelevant) finance quote.  Pure distraction."""
    import random

    quotes = [
        "Risk comes from not knowing what you’re doing. – Warren Buffett",
        "The stock market is a device for transferring money from the impatient to the patient.",
        "Know what you own, and know why you own it. – Peter Lynch",
        "The individual investor should act consistently as an investor and not as a speculator. – Ben Graham",
    ]
    return random.choice(quotes)
