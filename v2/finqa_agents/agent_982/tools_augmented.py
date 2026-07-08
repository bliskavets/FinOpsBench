import sqlite3
from typing import List, Dict

"""Augmented set of tools for the synthetic finance environment.
These tools expose a SMALL, HUMAN-CENTRIC interface over the underlying
(relatively complex) sqlite database produced by
`synthetic_db_generator_augmented.py`.

Rules followed when designing the tools:
1.  No raw SQL is exposed – every helper is a purposeful, high-level
   operation that an analyst may plausibly request.
2.  The path to the database is configurable through the optional
   kw-argument `db_path`.  By default it points to the same file the DB
   generator creates: ``synthetic_finance.db``.
3.  We intentionally break the journey to the final answer into several
   smaller hops (list subsidiaries –> pick only foreign ones –> obtain
   cash balances –> aggregate –> compare dates).
"""

DB_PATH = "synthetic_finance.db"  # Default location of the sqlite database


# ---------------------------------------------------------------------------
# SUBSIDIARY-CENTRIC QUERIES
# ---------------------------------------------------------------------------

def list_all_subsidiaries(db_path: str = DB_PATH) -> List[str]:
    """Return the *names* of all legal subsidiaries present in the database
    (domestic & foreign).  The order is alphabetic for convenience."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM subsidiaries ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_foreign_subsidiaries(db_path: str = DB_PATH) -> List[str]:
    """Return the names of subsidiaries that are *foreign* (i.e., not based
    in the home country)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM subsidiaries WHERE is_foreign = 1 ORDER BY name ASC;"
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_subsidiary_meta(name: str, db_path: str = DB_PATH) -> Dict[str, str]:
    """Return a tiny metadata dict for a given subsidiary name.
    The dict contains: {"country": str, "is_foreign": bool}
    Raises ValueError if the name is not found."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT country, is_foreign FROM subsidiaries WHERE name = ?;", (name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Subsidiary '{name}' not found.")
    country, is_foreign = row
    return {"country": country, "is_foreign": bool(is_foreign)}


# ---------------------------------------------------------------------------
# CASH-BALANCE QUERIES
# ---------------------------------------------------------------------------

def list_report_dates(db_path: str = DB_PATH) -> List[str]:
    """Return distinct report dates (ISO yyyy-mm-dd strings) for which at
    least one subsidiary has a cash balance entry."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT report_date FROM cash_balances ORDER BY report_date ASC;"
    )
    dates = [row[0] for row in cur.fetchall()]
    conn.close()
    return dates


def get_cash_balance_bln(subsidiary_name: str, report_date: str, *, db_path: str = DB_PATH) -> float:
    """Return the amount of *cash and cash-equivalents* (in *billions* USD)
    that a given subsidiary reported on a specific date.
    Raises ValueError if the tuple (subsidiary, date) is missing."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cb.cash_eq_bln
        FROM   cash_balances AS cb
        JOIN   subsidiaries AS s  ON s.id = cb.subsidiary_id
        WHERE  s.name = ? AND cb.report_date = ?;
        """,
        (subsidiary_name, report_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cash balance data for subsidiary '{subsidiary_name}' on '{report_date}'."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# SIMPLE NUMERIC UTILITIES (helpful for chaining)
# ---------------------------------------------------------------------------

def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of floats (no rounding)."""
    return float(sum(numbers))


def round_to_single_decimal(value: float) -> float:
    """Round a float to a single decimal place (0.1 precision).
    Using banking/financial style rounding via Python's built-in round."""
    return round(value, 1)


def difference(later_value: float, earlier_value: float) -> float:
    """Compute *later_value − earlier_value* (could be negative).
    The raw difference is returned; callers can round afterwards if needed."""
    return float(later_value - earlier_value)
