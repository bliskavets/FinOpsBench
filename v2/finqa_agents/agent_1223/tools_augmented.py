import sqlite3
from typing import List, Optional, Tuple

"""
Augmented Toolset for Synthetic Finance Environment
===================================================
Each tool below is *purposefully* limited in scope so that an agent has to
chain several of them together in order to solve the task.  Direct "one-shot"
accessors that would return the final answer are **not** provided.

Schema Reference (see synthetic_db_generator_augmented.py)
---------------------------------------------------------
entities(id, name)
metrics(id, name)
periods(id, year, quarter, period_label)
metric_values(id, entity_id, metric_id, period_id, value, unit)

All helper functions default to opening the SQLite database file
`synthetic_finance.db` located in the current working directory.  A caller may
override this by supplying `db_path` explicitly.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level lookup helpers (ID discovery)
# ---------------------------------------------------------------------------

def get_entity_id(entity_name: str, *, db_path: Optional[str] = None) -> int:
    """Return the primary-key *id* for a given bank/entity name."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Entity '{entity_name}' not found in database {path}.")
    return int(row[0])


def get_metric_id(metric_name: str, *, db_path: Optional[str] = None) -> int:
    """Return the primary-key *id* for a metric given its canonical name."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database {path}.")
    return int(row[0])


def get_period_id(year: int, quarter: int = 4, *, db_path: Optional[str] = None) -> int:
    """Return the primary-key *id* for a (year, quarter) period combination.

    Parameters
    ----------
    year : int
        Calendar year, e.g. 2017.
    quarter : int, default 4
        Fiscal quarter (1-4).  We use Q4 for year-end (Dec-31) data points.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM periods WHERE year = ? AND quarter = ?;", (year, quarter)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Period (year={year}, quarter={quarter}) not present in DB {path}.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Core financial data accessor (still abstracted)
# ---------------------------------------------------------------------------

def get_metric_value_by_ids(
    entity_id: int,
    metric_id: int,
    period_id: int,
    *,
    db_path: Optional[str] = None,
) -> float:
    """Return the numeric *value* for a (entity_id, metric_id, period_id) tuple.

    The function purposely accepts internal IDs only, making it necessary to
    use the other lookup helpers first.  Values are stored in **billions of
    USD** for this particular dataset.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM metric_values
        WHERE entity_id  = ?
          AND metric_id  = ?
          AND period_id  = ?;
        """,
        (entity_id, metric_id, period_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            "No metric_value found for the supplied IDs: "
            f"entity_id={entity_id}, metric_id={metric_id}, period_id={period_id}."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Numeric utilities (pure Python)
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float, *, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    A positive number represents an increase, negative a decrease.  The result
    is rounded to *decimals* decimal places (default: 1).
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, decimals)


def format_percentage(value: float, *, decimals: int = 1) -> str:
    """Return a *human-readable* percentage string, e.g. 15.1 → "15.1%"."""
    return f"{round(value, decimals):.{decimals}f}%" if decimals > 0 else f"{round(value)}%"

# ---------------------------------------------------------------------------
# Optional distractor utilities (not needed for the correct solution)
# ---------------------------------------------------------------------------

def list_all_metric_names(*, db_path: Optional[str] = None) -> List[str]:
    """Return the names of every metric present in the database.

    This helper is **not** required to solve the target question but is
    provided to introduce a potential distraction pathway for naive agents.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_random_competitor_values(metric_name: str, *, db_path: Optional[str] = None) -> List[Tuple[str, float]]:
    """Return the specified *metric* for competitor banks only (noise).

    This deliberately gives partial information unrelated to Citi, nudging an
    inattentive agent down a wrong branch.  It is *never* needed for the
    genuine answer.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM entities WHERE name != 'Citi';")
    competitor_ids = [row[0] for row in cur.fetchall()]
    if not competitor_ids:
        return []

    metric_id = get_metric_id(metric_name, db_path=path)
    placeholder = ",".join(["?"] * len(competitor_ids))
    query = (
        "SELECT e.name, mv.value "
        "FROM metric_values mv "
        "JOIN entities e ON e.id = mv.entity_id "
        "WHERE mv.metric_id = ? AND mv.entity_id IN (" + placeholder + ");"
    )
    cur.execute(query, (metric_id, *competitor_ids))
    result = [(row[0], float(row[1])) for row in cur.fetchall()]
    conn.close()
    return result