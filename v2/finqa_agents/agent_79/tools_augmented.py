import sqlite3
from math import floor
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # Path expected by all augmented tools

# ---------------------------------------------------------------------------
# INTERNAL HELPERS  (not exposed as tools)
# ---------------------------------------------------------------------------

def _open_conn():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility wrapper around cursor.fetchone() that closes the connection
    automatically. Returns the row tuple or None.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible / callable by the agent)
# ---------------------------------------------------------------------------

def lookup_year_id(fiscal_year: int) -> int:
    """Return the surrogate key (id) from the Years table for the given fiscal
    year.  Raises a ValueError if the year is not present.
    """
    row = _fetch_one("SELECT id FROM years WHERE year = ?;", (fiscal_year,))
    if row is None:
        raise ValueError(f"Year {fiscal_year} not found in database")
    return int(row[0])


def lookup_metric_id(metric_name: str) -> int:
    """Return the surrogate key (id) from the Metrics table for the given metric
    (e.g., 'atoi'). Raises ValueError if not present.
    """
    name_norm = metric_name.lower().strip()
    row = _fetch_one("SELECT id FROM metrics WHERE LOWER(name) = ?;", (name_norm,))
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database")
    return int(row[0])


def get_metric_value(year_id: int, metric_id: int) -> float:
    """Return the numeric value (as float) for the given year_id / metric_id
    combo from the metric_values fact table.  Raises ValueError if the combo
    does not exist.
    """
    row = _fetch_one(
        """
        SELECT value
          FROM metric_values
         WHERE year_id  = ?
           AND metric_id = ?;
        """,
        (year_id, metric_id),
    )
    if row is None:
        raise ValueError(
            f"No metric value found for year_id={year_id} metric_id={metric_id}"
        )
    return float(row[0])


def compute_delta(later: float, earlier: float) -> float:
    """Simple arithmetic difference later - earlier (can be negative)."""
    return later - earlier


def compute_truncated_percentage(delta: float, base: float) -> float:
    """Return (delta/base)*100 truncated (not rounded) to one decimal place."""
    if base == 0:
        raise ZeroDivisionError("Base value cannot be zero for percentage calc")
    pct = delta / base * 100.0
    return floor(pct * 10) / 10.0

# ---------------------------------------------------------------------------
# IRRELEVANT / DISTRACTION TOOLS – Increase surface area
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return names of all metrics present in the Metrics dimension."""
    rows = _fetch_all("SELECT name FROM metrics ORDER BY name;")
    return [r[0] for r in rows]


def get_division_metric(division_name: str, year: int, metric: str) -> float:
    """Fetch a random division-level metric (noise; not useful for target task)."""
    row = _fetch_one(
        """
        SELECT dm.value
          FROM division_metrics dm
          JOIN divisions d  ON d.id  = dm.division_id
          JOIN years     y  ON y.id  = dm.year_id
         WHERE LOWER(d.name) = ?
           AND y.year         = ?
           AND LOWER(dm.metric_name) = ?;
        """,
        (division_name.lower(), year, metric.lower()),
    )
    if row is None:
        raise ValueError("Requested division metric not found")
    return float(row[0])
