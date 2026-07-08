import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------  Internal helpers  ---------------------------

def _fetchone(query: str, params: tuple = ()):  # returns first column of first row
    """Executes *query* and returns the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for query: %s params=%s" % (query, params))
    return row[0]


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------  Public tools  -----------------------------


def get_all_entities() -> List[str]:
    """Return the list of every entity name present in the database."""
    rows = _fetchall("SELECT entity_name FROM entities ORDER BY entity_name;")
    return [r[0] for r in rows]


def search_entities(keyword: str) -> List[str]:
    """Return entities whose name *contains* the given *keyword* (case-insensitive)."""
    rows = _fetchall(
        """SELECT entity_name FROM entities WHERE LOWER(entity_name) LIKE LOWER(?) ORDER BY entity_name;""",
        (f"%{keyword}%",),
    )
    return [r[0] for r in rows]


def get_metrics_for_entity(entity_name: str) -> List[str]:
    """Return the list of metric names that have measurements for *entity_name*."""
    rows = _fetchall(
        """
        SELECT DISTINCT m.metric_name
        FROM measurements x
        JOIN entities  e ON e.entity_id = x.entity_id
        JOIN metrics   m ON m.metric_id = x.metric_id
        WHERE e.entity_name = ?
        ORDER BY m.metric_name;
        """,
        (entity_name,),
    )
    return [r[0] for r in rows]


def get_metric_description(metric_name: str) -> str:
    """Return the textual description for *metric_name*."""
    return _fetchone("SELECT description FROM metrics WHERE metric_name = ?;", (metric_name,))


def get_years_available(entity_name: str, metric_name: str) -> List[int]:
    """Return the list of years that have data for the given entity and metric."""
    rows = _fetchall(
        """
        SELECT year FROM measurements x
        JOIN entities e ON e.entity_id = x.entity_id
        JOIN metrics  m ON m.metric_id = x.metric_id
        WHERE e.entity_name = ? AND m.metric_name = ?
        ORDER BY year;
        """,
        (entity_name, metric_name),
    )
    return [int(r[0]) for r in rows]


def get_value(entity_name: str, metric_name: str, year: int) -> int:
    """Return the *value_millions* for (entity, metric, year)."""
    return int(
        _fetchone(
            """
            SELECT value_millions
            FROM measurements x
            JOIN entities e ON e.entity_id = x.entity_id
            JOIN metrics  m ON m.metric_id = x.metric_id
            WHERE e.entity_name = ? AND m.metric_name = ? AND year = ?;
            """,
            (entity_name, metric_name, year),
        )
    )


def subtract_values(later_year_value: int, earlier_year_value: int) -> int:
    """Simple arithmetic difference helper: later − earlier."""
    return later_year_value - earlier_year_value

# ----------------------  Distractor / auxiliary tools  ---------------------


def get_latest_value(entity_name: str, metric_name: str) -> int:
    """Return the *most recent* measurement available for (entity, metric)."""
    row = _fetchone(
        """
        SELECT value_millions
        FROM measurements x
        JOIN entities e ON e.entity_id = x.entity_id
        JOIN metrics  m ON m.metric_id = x.metric_id
        WHERE e.entity_name = ? AND m.metric_name = ?
        ORDER BY year DESC
        LIMIT 1;
        """,
        (entity_name, metric_name),
    )
    return int(row)


def compute_percentage_change(later: int, earlier: int) -> float:
    """Return percentage change rounded to two decimals."""
    if earlier == 0:
        raise ValueError("Cannot compute percentage change from a zero base value.")
    return round((later - earlier) / earlier * 100, 2)
