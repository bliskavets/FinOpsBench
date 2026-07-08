import os
import sqlite3
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# DB connection helper (read-only)
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Have you executed the generator?"
        )
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  High-level TOOLS exposed to the autonomous agent
# ---------------------------------------------------------------------------


def list_reporting_dates() -> List[str]:
    """Return every reporting period available in the data base as ISO dates."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT as_of_date FROM reporting_period ORDER BY as_of_date;")
        return [row[0] for row in cur.fetchall()]


def list_categories_with_unrecognized_balance(as_of_date: str) -> List[str]:
    """Return the *award categories* (e.g. RSRS, RPSRS, OPTIONS …) that have an
    UNRECOGNISED compensation entry on *as_of_date*.
    """
    sql = (
        "SELECT DISTINCT at.category "
        "FROM   unrecognized_compensation uc "
        "JOIN   reporting_period rp ON rp.id = uc.period_id "
        "JOIN   award_type      at ON at.id = uc.award_id "
        "WHERE  rp.as_of_date = ? "
        "ORDER  BY at.category;"
    )
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, (as_of_date,))
        return [row[0] for row in cur.fetchall()]


def list_award_codes_by_category(category: str) -> List[str]:
    """Return the *award codes* that belong to a given high-level *category*.
    Example: list_award_codes_by_category("RSRS") → ["RSRS2009", "RSRS2010", …]
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT code FROM award_type WHERE category = ? ORDER BY code;", (category,)
        )
        return [row[0] for row in cur.fetchall()]


def describe_award_code(award_code: str) -> str:
    """Return the human-readable *name* of an award code (metadata)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM award_type WHERE code = ?;", (award_code,))
        row = cur.fetchone()
    return "" if row is None else str(row[0])


def get_unrecognized_compensation(as_of_date: str, award_code: str) -> Optional[float]:
    """Return the amount (in million USD) of UNRECOGNISED compensation for a
    particular award *code* on the specified date.  *None* is returned if no
    record exists.
    """
    sql = (
        "SELECT uc.amount_million "
        "FROM   unrecognized_compensation uc "
        "JOIN   reporting_period rp ON rp.id = uc.period_id "
        "JOIN   award_type      at ON at.id = uc.award_id "
        "WHERE  rp.as_of_date = ? AND at.code = ?;"
    )
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, (as_of_date, award_code))
        row = cur.fetchone()
    return None if row is None else float(row[0])

# --------------------------  Distractor tool -------------------------------

def get_recognized_compensation(as_of_date: str, award_code: str) -> Optional[float]:
    """Return the *recognised* compensation value (noise – rarely useful)."""
    sql = (
        "SELECT rc.amount_million "
        "FROM   recognized_compensation rc "
        "JOIN   reporting_period rp ON rp.id = rc.period_id "
        "JOIN   award_type      at ON at.id = rc.award_id "
        "WHERE  rp.as_of_date = ? AND at.code = ?;"
    )
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, (as_of_date, award_code))
        row = cur.fetchone()
    return None if row is None else float(row[0])


__all__ = [
    # Discovery helpers
    "list_reporting_dates",
    "list_categories_with_unrecognized_balance",
    "list_award_codes_by_category",
    "describe_award_code",
    # Core quantitative tool
    "get_unrecognized_compensation",
    # Noise / distractor
    "get_recognized_compensation",
]
