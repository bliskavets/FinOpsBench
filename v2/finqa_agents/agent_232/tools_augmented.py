import sqlite3
from typing import List, Optional

# Path to the augmented SQLite database that gets produced by
# `synthetic_db_generator_augmented.py`.
DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only (not exported as a tool)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = (), db_path: str = DB_PATH):
    """Utility to run a SELECT query and return all rows."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOLS THAT AN AGENT CAN USE
# ---------------------------------------------------------------------------


def list_all_business_segments(db_path: str = DB_PATH) -> List[str]:
    """Return the names of all business segments available in the database."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name;", db_path=db_path)
    return [r[0] for r in rows]


def list_all_metrics(db_path: str = DB_PATH) -> List[str]:
    """Return the names of every financial metric that is stored (e.g. net_revenue)."""
    rows = _fetchall("SELECT name FROM metrics ORDER BY name;", db_path=db_path)
    return [r[0] for r in rows]


def get_available_years_for_segment_metric(segment: str, metric: str, db_path: str = DB_PATH) -> List[int]:
    """Return a sorted list of fiscal years that have data for a given segment+metric."""
    query = (
        """
        SELECT sm.year
        FROM segment_metrics sm
        JOIN segments s  ON s.id  = sm.segment_id
        JOIN metrics  m ON m.id  = sm.metric_id
        WHERE s.name = ? AND m.name = ?
        ORDER BY sm.year;
        """
    )
    rows = _fetchall(query, (segment, metric), db_path)
    return [r[0] for r in rows]


def get_metric_value(segment: str, metric: str, year: int, db_path: str = DB_PATH) -> Optional[int]:
    """Return the *amount_millions* for the given segment/metric/year combination.

    If the tuple does not exist, ``None`` is returned.
    """
    query = (
        """
        SELECT sm.amount_millions
        FROM segment_metrics sm
        JOIN segments s  ON s.id  = sm.segment_id
        JOIN metrics  m ON m.id  = sm.metric_id
        WHERE s.name = ? AND m.name = ? AND sm.year = ?;
        """
    )
    rows = _fetchall(query, (segment, metric, year), db_path)
    return rows[0][0] if rows else None


def calculate_difference(later_value: int, earlier_value: int) -> int:
    """Compute the difference ``later_value – earlier_value`` (YOY change).

    A negative result indicates a decline compared to the earlier period.
    """
    return later_value - earlier_value

# ---------------------------------------------------------------------------
# Additional *distractor* tool (not needed for the correct plan but available)
# ---------------------------------------------------------------------------


def lookup_currency_symbol(currency_code: str, db_path: str = DB_PATH) -> Optional[str]:
    """Return the symbol for a given ISO currency code (e.g., USD → $).

    Included purely as a distraction; the current task is entirely in USD.
    """
    rows = _fetchall(
        "SELECT symbol FROM currencies WHERE code = ?;", (currency_code,), db_path
    )
    return rows[0][0] if rows else None