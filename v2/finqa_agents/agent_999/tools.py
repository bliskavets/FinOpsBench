import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # All tools assume the DB is created at this path


def _get_connection() -> sqlite3.Connection:
    """Internal helper that returns a read-only connection to the SQLite DB."""
    # The URI flag `mode=ro` opens the DB in read-only mode which is enough for querying.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# -------------------------------------------------------------
# Primary information-retrieval tools (needed to solve the task)
# -------------------------------------------------------------

def get_outstanding_securities_for_plan(plan_category: str) -> int:
    """Return the number of securities to be issued upon exercise (outstanding)
    for the specified equity compensation plan category.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT outstanding
        FROM equity_compensation_plan_info
        WHERE lower(plan_category) = lower(?)
        LIMIT 1;
        """,
        (plan_category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Plan category '{plan_category}' not found in the database.")
    return int(row[0])


def get_remaining_securities_for_plan(plan_category: str) -> int:
    """Return the number of securities remaining available for future issuance
    for the specified equity compensation plan category.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT remaining
        FROM equity_compensation_plan_info
        WHERE lower(plan_category) = lower(?)
        LIMIT 1;
        """,
        (plan_category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Plan category '{plan_category}' not found in the database.")
    return int(row[0])


# -------------------------------------------------------------
# Supplementary / convenience tools (not strictly necessary but
# can be used by an agent for different reasoning paths)
# -------------------------------------------------------------

def list_all_plan_categories() -> List[str]:
    """Return a list with the textual names of all equity compensation plan categories
    present in the database (e.g., approved by security holders, total, etc.)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT plan_category FROM equity_compensation_plan_info;")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return `part / whole` expressed as a percentage string rounded to the
    specified number of decimal places (default = 1). For example,
    compute_percentage(1, 4) -> "25.0%".

    This tool performs *no validation*; callers must ensure `whole` is non-zero.
    """
    if whole == 0:
        raise ZeroDivisionError("The 'whole' component must be non-zero.")
    pct = part / whole * 100
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(pct)
