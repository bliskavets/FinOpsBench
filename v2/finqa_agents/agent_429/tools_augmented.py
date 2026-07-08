import sqlite3
from pathlib import Path
from functools import lru_cache
from typing import List, Optional

"""
A richer – and noisier – toolkit that sits on top of the *augmented* synthetic
finance database.  Compared with the original `tools.py`, we purposefully expose
lower-level primitives (IDs instead of names) so that an agent must orchestrate
multiple tool invocations to reach the final answer.

High-level overview of available helpers
---------------------------------------
1.   get_entity_id(entity_name)               – map a human name to its row-ID
2.   get_year_id(year_int)                    – map a calendar year to its row-ID
3.   get_return_series_value(entity_id, year_id, series_type)
                                              – fetch the numeric datapoint
4.   compute_percentage_change(start, end)    – arithmetic helper
5.   list_entities()                          – full list of entity names
6.   list_years()                             – all calendar years present
7.   get_noise_metric(entity_id, metric_name) – red-herring helper (irrelevant)

Only a subset of these is *needed* to solve the ground-truth question; the rest
exist to enlarge the search-space and tempt an unwary agent down the wrong
path.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached SQLite connection to the augmented database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected augmented synthetic database at {DB_PATH}. Have you run "
            "synthetic_db_generator_augmented.py ?"
        )
    # read-only mode via `uri=true` + `mode=ro`
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Entity helpers
# ---------------------------------------------------------------------------

def list_entities() -> List[str]:
    """Return names of all entities stored in the database (for discovery)."""
    cur = _get_connection().cursor()
    cur.execute("SELECT name FROM entities ORDER BY name")
    return [row[0] for row in cur.fetchall()]


def get_entity_id(entity_name: str) -> Optional[int]:
    """Map an entity *name* to its integer primary-key ID."""
    cur = _get_connection().cursor()
    cur.execute("SELECT id FROM entities WHERE name = ?", (entity_name,))
    row = cur.fetchone()
    return row[0] if row else None


def get_entity_category(entity_name: str) -> Optional[str]:
    """Return the category associated with a given entity (e.g. 'index')."""
    cur = _get_connection().cursor()
    cur.execute("SELECT category FROM entities WHERE name = ?", (entity_name,))
    r = cur.fetchone()
    return r[0] if r else None

# ---------------------------------------------------------------------------
# Year helpers
# ---------------------------------------------------------------------------

def list_years() -> List[int]:
    """Return all calendar years available in the DB (sorted)."""
    cur = _get_connection().cursor()
    cur.execute("SELECT year FROM calendar_years ORDER BY year")
    return [row[0] for row in cur.fetchall()]


def get_year_id(year: int) -> Optional[int]:
    """Convert a calendar year (e.g. 2011) into its surrogate DB key."""
    cur = _get_connection().cursor()
    cur.execute("SELECT id FROM calendar_years WHERE year = ?", (year,))
    r = cur.fetchone()
    return r[0] if r else None

# ---------------------------------------------------------------------------
# Financial series access
# ---------------------------------------------------------------------------

def get_return_series_value(entity_id: int, year_id: int, series_type: str) -> Optional[float]:
    """Retrieve a single numeric value from `return_series`.

    Parameters
    ----------
    entity_id : int
        Primary-key ID for the entity (see `get_entity_id`).
    year_id : int
        Primary-key ID for the calendar year (see `get_year_id`).
    series_type : str
        Which series to fetch. Typical values include 'cumulative', 'price',
        'dividend_yield'.  Only 'cumulative' is relevant for the task at hand.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT value
        FROM return_series
        WHERE entity_id = ? AND year_id = ? AND series_type = ?
        """,
        (entity_id, year_id, series_type),
    )
    r = cur.fetchone()
    return float(r[0]) if r else None


# ---------------------------------------------------------------------------
# Noise – purely a distraction
# ---------------------------------------------------------------------------

def get_noise_metric(entity_id: int, metric_name: str) -> Optional[float]:
    """Fetch a random financial metric (not needed for the core question)."""
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT metric_value
        FROM noise_metrics
        WHERE entity_id = ? AND metric_name = ?
        """,
        (entity_id, metric_name),
    )
    r = cur.fetchone()
    return float(r[0]) if r else None

# ---------------------------------------------------------------------------
# Math helper
# ---------------------------------------------------------------------------

def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Compute pct-change from start➜end rounded to one decimal place."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change.")
    return round(((end_value - start_value) / start_value) * 100.0, 1)
