import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper – internal only
# -----------------------------------------------------------------------------

def _connect():
    """Return a new sqlite3 connection to the synthetic DB.
    The connection uses row factory so we can access columns by name.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

# -----------------------------------------------------------------------------
# Public TOOLING API
# -----------------------------------------------------------------------------

def get_state_local_tax_percentages() -> Dict[int, float]:
    """Return the *percentage* values for the metric
    "state and local income taxes after federal income tax effects" for all
    available years in the database.

    Returns
    -------
    Dict[int, float]
        Mapping {year: percentage}
    """
    query = (
        "SELECT year, percentage FROM tax_components "
        "WHERE metric = 'state_local_after_federal' ORDER BY year;"
    )
    with _connect() as conn:
        rows = conn.execute(query).fetchall()
    return {int(r["year"]): float(r["percentage"]) for r in rows}


def get_healthcare_trend_rates() -> Tuple[float, float]:
    """Return the pair (old_rate, new_rate) for the health-care cost trend
    rate change stored in the database.

    Only the very first (or only) record is returned; the DB is designed so it
    contains exactly one such row for the purposes of the task.
    """
    query = "SELECT old_rate, new_rate FROM healthcare_trend_change LIMIT 1;"
    with _connect() as conn:
        row = conn.execute(query).fetchone()
    if row is None:
        raise RuntimeError("healthcare_trend_change table is empty – DB corrupt?")
    return float(row["old_rate"]), float(row["new_rate"])
