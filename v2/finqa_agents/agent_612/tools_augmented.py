import sqlite3
from typing import List, Dict, Optional, Union

"""
Augmented Tool Set for the synthetic_finance.db created by
synthetic_db_generator_augmented.py

The interface purposefully exposes multiple overlapping abstractions so that
an agent has to choose the right combination of tools.  All functions are
stateless – each call opens its own read-only connection to the database and
closes it afterwards.

IMPORTANT
=========
The ground-truth path that leads to the answer requires *at least* the
following hops:
    1. Resolve the commodity names to internal IDs (or fetch metadata).
    2. Retrieve the *average* yearly price metric for the year 2017.
    3. Compute the percentage relationship between Natural Gas and WTI Oil.

Additional helper / distractor tools are exposed as well to enlarge the
search-space.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a new SQLite connection (read-only by convention)."""
    return sqlite3.connect(DB_PATH)


def _maybe_name_to_id(conn: sqlite3.Connection, name_or_id: Union[int, str]) -> int:
    """Utility that converts either an integer ID or a name to an ID."""
    if isinstance(name_or_id, int):
        return name_or_id
    cur = conn.cursor()
    cur.execute("SELECT id FROM commodities WHERE LOWER(name) = LOWER(?)", (name_or_id,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Commodity '{name_or_id}' not found in DB")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools (exposed to the agent) ---------------------------------------
# ---------------------------------------------------------------------------

def list_all_commodities() -> List[str]:
    """Return the list of all commodity names present in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM commodities ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_commodity_details(name: str) -> Dict[str, Optional[str]]:
    """Return a dictionary with metadata for the given commodity name.

    Example return value::
        {
            'id': 3,
            'name': 'Natural Gas',
            'category': 'Gas',
            'unit': '$/mmbtu'
        }
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT c.id, c.name, c.category, u.unit
            FROM commodities AS c
            LEFT JOIN commodity_units AS u ON u.commodity_id = c.id
            WHERE LOWER(c.name) = LOWER(?)
        """, (name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Commodity '{name}' not found.")
        return {"id": row[0], "name": row[1], "category": row[2], "unit": row[3]}


def list_commodities_by_category(category: str) -> List[str]:
    """Return commodity names that belong to a given category (case-insensitive)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM commodities WHERE LOWER(category) = LOWER(?) ORDER BY name",
            (category,),
        )
        return [r[0] for r in cur.fetchall()]


def list_metrics_for_commodity_year(name_or_id: Union[int, str], year: int) -> List[str]:
    """Return the list of metric labels (e.g., average, high, low) available for the
    given commodity and year.
    """
    with _get_connection() as conn:
        cid = _maybe_name_to_id(conn, name_or_id)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT metric
            FROM prices_yearly
            WHERE commodity_id = ? AND year = ?
            ORDER BY metric
            """,
            (cid, year),
        )
        return [row[0] for row in cur.fetchall()]


def get_yearly_metric_value(name_or_id: Union[int, str], year: int, metric: str) -> Optional[float]:
    """Return the numeric value stored for (commodity, year, metric).

    Parameters
    ----------
    name_or_id : int or str
        Either the internal commodity ID or its human-readable name.
    year : int
    metric : str
        A textual label such as 'average', 'high', 'low'. Case-insensitive.
    """
    with _get_connection() as conn:
        cid = _maybe_name_to_id(conn, name_or_id)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM prices_yearly
            WHERE commodity_id = ? AND year = ? AND LOWER(metric) = LOWER(?)
            """,
            (cid, year, metric),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_yearly_average_price(name_or_id: Union[int, str], year: int) -> Optional[float]:
    """Shorthand to fetch the 'average' yearly metric for a commodity."""
    return get_yearly_metric_value(name_or_id, year, "average")


def get_monthly_average_price(name_or_id: Union[int, str], year: int, month: int) -> Optional[float]:
    """Return the stored average price for the given month (1-12). Mainly a distractor."""
    if not 1 <= month <= 12:
        raise ValueError("month must be in the range 1–12")
    with _get_connection() as conn:
        cid = _maybe_name_to_id(conn, name_or_id)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT average_price
            FROM prices_monthly
            WHERE commodity_id = ? AND year = ? AND month = ?
            """,
            (cid, year, month),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Convert a ratio to a string percentage, e.g., 0.0553 -> "5.53%"."""
    if whole == 0:
        raise ValueError("Cannot calculate percentage: denominator is zero.")
    pct = (part / whole) * 100
    return f"{pct:.{precision}f}%"