import sqlite3
from datetime import datetime
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration --------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # The path created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) ------------------------------------

def _connect():
    """Return a new SQLite connection (caller must close)."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------

def get_canonical_metric_names() -> List[str]:
    """
    Return the list of *canonical* metric names that exist in the database.
    A canonical name is the official name stored in the `metrics.name` column.
    The list is **not** guaranteed to be sorted.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def resolve_metric_id(metric_name_or_alias: str) -> Optional[int]:
    """
    Resolve a textual metric reference (canonical name *or* alias) to the
    corresponding internal metric ID.  If the metric cannot be resolved, the
    function returns None.
    """
    conn = _connect()
    cur = conn.cursor()

    # Try canonical name first
    cur.execute("SELECT id FROM metrics WHERE LOWER(name) = LOWER(?);", (metric_name_or_alias,))
    row = cur.fetchone()
    if row is not None:
        conn.close()
        return row[0]

    # Fall back to alias
    cur.execute(
        """
        SELECT metric_id
        FROM metric_aliases
        WHERE LOWER(alias) = LOWER(?);
        """,
        (metric_name_or_alias,),
    )
    row = cur.fetchone()
    conn.close()
    if row is not None:
        return row[0]
    return None


def get_years_for_metric(metric_id: int) -> List[int]:
    """
    List all fiscal years for which a value exists for the specified metric ID.
    The returned list may be empty if the metric exists but has no recorded
    values (edge-case).
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT year FROM yearly_metric_values WHERE metric_id = ?;",
        (metric_id,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_metric_value(metric_id: int, year: int) -> float:
    """
    Retrieve the numeric value for a given (metric_id, year) pair.  Values are
    stored plain (e.g., 2.58) and **already expressed as percentages** when
    applicable.  Raises ValueError if no entry is found.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM yearly_metric_values
        WHERE metric_id = ? AND year = ?;
        """,
        (metric_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No value found for metric_id={metric_id} in year {year}.")
    return row[0]


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute and return the percentage change from *old_value* to *new_value*.
    A decrease results in a negative number.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero – cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (plausible but *not* required) ---------------

def get_stock_price_on(date_str: str) -> float:
    """
    Fetch the (synthetic) closing stock price on the given YYYY-MM-DD date. If
    the date is not present in the DB, a ValueError is raised.  Included to
    increase the search space for agents.
    """
    # Basic sanity check of the date format (throws ValueError on invalid)
    datetime.strptime(date_str, "%Y-%m-%d")

    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT close_price FROM stock_prices WHERE date = ?;", (date_str,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No stock price found for date {date_str}.")
    return row[0]


# ---------------------------------------------------------------------------
# Expose descriptions for libraries that rely on `.description` --------------

for _name, _func in list(globals().items()):
    if callable(_func) and _name.startswith("get_") or _name.startswith("compute_") or _name.startswith("resolve_"):
        if not hasattr(_func, "description"):
            _func.description = _func.__doc__ or "(no description)"

# Public API -----------------------------------------------------------------
__all__ = [
    "get_canonical_metric_names",
    "resolve_metric_id",
    "get_years_for_metric",
    "get_metric_value",
    "compute_percentage_change",
    "get_stock_price_on",
]
