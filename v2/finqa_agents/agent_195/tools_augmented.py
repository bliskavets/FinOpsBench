import sqlite3
from functools import lru_cache
from typing import List, Dict

# -----------------------------------------------------------------------------
# Connection helper (read-only)
# -----------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # path where synthetic_db_generator_augmented.py stores the DB

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached *read-only* connection to the synthetic finance DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# Core tools that will be genuinely helpful for the task
# -----------------------------------------------------------------------------

def list_reporting_periods() -> List[str]:
    """Return every ISO date (YYYY-MM-DD) that exists in the reporting_period table, sorted ascending."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT as_of_date FROM reporting_period ORDER BY as_of_date ASC;")
    rows = cur.fetchall()
    return [row[0] for row in rows]


def get_total_combined_nol_billion(as_of_date: str) -> float:
    """Return the amount in billions for the *combined* net operating loss category for a given period.

    The *combined* category represents the total federal + state loss figure mentioned in narrative text.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT na.amount_billion
        FROM nol_amount na
        JOIN reporting_period rp   ON rp.id = na.period_id
        JOIN nol_category  nc      ON nc.id = na.category_id
        WHERE rp.as_of_date = ?
          AND nc.name       = 'combined';
        """,
        (as_of_date,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No combined NOL amount stored for period {as_of_date}")
    return float(row[0])


def list_breakdown_labels(as_of_date: str) -> List[str]:
    """Return all distinct description labels that exist in *nol_breakdown* for the given date."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT nb.description
        FROM nol_breakdown nb
        JOIN reporting_period rp ON rp.id = nb.period_id
        WHERE rp.as_of_date = ?
        ORDER BY nb.description ASC;
        """,
        (as_of_date,),
    )
    rows = cur.fetchall()
    return [row[0] for row in rows]


def get_breakdown_amount_by_label(as_of_date: str, description_label: str) -> float:
    """Return the *amount in billions* for the specified *description_label* within the given period.

    If multiple rows match (should not happen for canonical dataset) the amounts are summed.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(nb.amount_billion)
        FROM nol_breakdown nb
        JOIN reporting_period rp ON rp.id = nb.period_id
        WHERE rp.as_of_date   = ?
          AND nb.description  = ?;
        """,
        (as_of_date, description_label),
    )
    row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError(
            f"No breakdown record found for description '{description_label}' on {as_of_date}"
        )
    return float(row[0])


def calculate_percentage(part: float, whole: float) -> float:
    """Return *part* as a percentage of *whole*, rounded to the nearest whole integer."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage.")
    return round((part / whole) * 100)

# -----------------------------------------------------------------------------
# Additional / distraction helpers (not strictly required for solving the task)
# -----------------------------------------------------------------------------

def get_nol_category_amounts_for_period(as_of_date: str) -> Dict[str, float]:
    """Return a mapping from every available *category name* to its amount (in billions) for the given period."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT nc.name, na.amount_billion
        FROM nol_amount na
        JOIN nol_category nc  ON nc.id = na.category_id
        JOIN reporting_period rp ON rp.id = na.period_id
        WHERE rp.as_of_date = ?;
        """,
        (as_of_date,),
    )
    return {name: amt for name, amt in cur.fetchall()}


def get_recent_period_with_highest_combined_nol() -> str:
    """Return the date that currently has the highest *combined* NOL figure in the database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rp.as_of_date
        FROM nol_amount na
        JOIN nol_category nc  ON nc.id = na.category_id
        JOIN reporting_period rp ON rp.id = na.period_id
        WHERE nc.name = 'combined'
        ORDER BY na.amount_billion DESC
        LIMIT 1;
        """,
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("Database appears to contain no combined NOL data at all.")
    return row[0]