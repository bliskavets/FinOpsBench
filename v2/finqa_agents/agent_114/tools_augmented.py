import sqlite3
from typing import List, Tuple, Optional, Dict, Any

"""
tools_augmented.py
------------------
A richer set of abstractions on top of the *augmented* synthetic database
created in step-5.  None of the functions exposes raw SQL to the agent; every
helper encapsulates a very specific, human-readable query that could be useful
("sometimes more, sometimes less") to solve tasks concerning tax liabilities.

Only a *subset* of these tools is strictly needed to answer our running
question; the remainder exist to lengthen the search-space and entice weaker
agents into dead-ends.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return an SQLite connection to the augmented finance DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def list_all_company_tickers() -> List[str]:
    """Return every company ticker stored in the database, sorted
    alphabetically (e.g. ["AAPL", "GOOG", "PPG", "XOM"])."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT ticker FROM companies ORDER BY ticker")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_company_identifier(ticker: str) -> Optional[int]:
    """Translate a company *ticker* (e.g. "PPG") into the internal numeric
    identifier used by the DB.  Returns *None* if the ticker is unknown."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE ticker = ?", (ticker,))
        row = cur.fetchone()
    return int(row[0]) if row else None


def list_all_tax_categories() -> List[Tuple[int, str]]:
    """Return a list of pairs *(category_id, description)* for every tax
    liability category present in the DB, ordered by *category_id*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, description FROM categories ORDER BY id")
        rows = cur.fetchall()
    return [(int(cid), desc) for cid, desc in rows]


def get_category_identifier(description_substr: str) -> Optional[int]:
    """Attempt to locate a category whose *description* contains the supplied
    substring (case-insensitive).  If found, return its identifier; otherwise
    return *None*.

    Example: ``get_category_identifier("interest and penalties")`` → 1
    """
    pattern = f"%{description_substr.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM categories
            WHERE lower(description) LIKE ?
            """,
            (pattern,),
        )
        row = cur.fetchone()
    return int(row[0]) if row else None


def get_years_with_liability(company_id: int, category_id: int) -> List[int]:
    """Return an **ascending** list of *years* for which the DB stores a
    liability entry for the given *(company, category)* pair."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM tax_liabilities
            WHERE company_id = ? AND category_id = ?
            ORDER BY year
            """,
            (company_id, category_id),
        )
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def get_liability_amount(company_id: int, category_id: int, year: int) -> Optional[float]:
    """Return the liability amount (in millions of USD) booked for the
    specified *(company, category, year)* triple.  If no entry exists, returns
    *None*.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions FROM tax_liabilities
            WHERE company_id = ? AND category_id = ? AND year = ?
            """,
            (company_id, category_id, year),
        )
        row = cur.fetchone()
    return float(row[0]) if row else None

# ---------------------------------------------------------------------------
# ADDITIONAL / POTENTIALLY DISTRACTING TOOLS
# ---------------------------------------------------------------------------

def get_average_liability_for_company(company_id: int) -> float:
    """Compute the arithmetic mean of *all* recorded liabilities (across every
    category and every year) for the specified *company*.  This information is
    usually **not** directly useful for the current task, but might be handy
    elsewhere.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT avg(amount_millions) FROM tax_liabilities
            WHERE company_id = ?
            """,
            (company_id,),
        )
        row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0


def get_average_liability_for_category(category_id: int) -> float:
    """Return the overall mean liability (in millions) across **all companies
    and all years** for the given *category*.  Mostly filler / trap data."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT avg(amount_millions) FROM tax_liabilities
            WHERE category_id = ?
            """,
            (category_id,),
        )
        row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0
