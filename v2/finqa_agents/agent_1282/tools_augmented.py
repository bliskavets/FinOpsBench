"""
tools_augmented.py
------------------
Higher-level, human-friendly helper functions that sit on top of the
augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

The idea is to force a multi-hop reasoning chain for an agent.  The agent will
have to:
  1. Translate a company name to an internal `entity_id`.
  2. Ask for the cumulative return *metric* value for two date labels via that
     numeric identifier.
  3. Feed the two raw numbers into a dedicated ROI helper.
  4. Finally, pretty-print the result as a percentage string.

Several additional convenience / distraction tools are exported as well.  They
are perfectly usable but entirely unnecessary for solving the target task.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# Default location of the SQLite DB the generators create
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – make sure DB exists first
# ---------------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH.resolve()} – did you run the DB generator?"
        )

# ---------------------------------------------------------------------------
# TOOL 1 – lookup entity id
# ---------------------------------------------------------------------------

def get_entity_id_by_name(name: str) -> Optional[int]:
    """Return the *internal* numeric identifier used for a given company / index
    name.  None is returned when the name does not exist in the DB.
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM entities WHERE name = ?", (name,))
        row = cur.fetchone()
    return None if row is None else int(row[0])

# ---------------------------------------------------------------------------
# TOOL 2 – fetch single metric value
# ---------------------------------------------------------------------------

def get_metric_value(entity_id: int, date_label: str, metric: str) -> Optional[float]:
    """Fetch the *value* for a given metric / entity / date combination.

    Parameters
    ----------
    entity_id : int
        The internal primary key for the desired entity.  Obtainable via
        `get_entity_id_by_name()`.
    date_label : str
        Must match the `date_label` column exactly (e.g. "december 31 , 2011").
    metric : str
        The metric name (e.g. "cumulative_total_return", "revenue", ...).
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pm.value
            FROM performance_metrics pm
            JOIN date_dim d ON d.id = pm.date_id
            WHERE pm.entity_id = ?
              AND d.date_label = ?
              AND pm.metric = ?
            """,
            (entity_id, date_label, metric),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# TOOL 3 – numeric ROI helper
# ---------------------------------------------------------------------------

def compute_roi(start_value: float, end_value: float) -> float:
    """Compute Return on Investment (ROI) as a *raw* percentage value.

    Example: 132 starting from 100 -> 32.0
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing ROI")
    return (end_value - start_value) / start_value * 100.0

# ---------------------------------------------------------------------------
# TOOL 4 – formatting helper
# ---------------------------------------------------------------------------

def format_percentage(value: float) -> str:
    """Round the float to the nearest whole number and append a percent sign."""
    return f"{round(value)}%"

# ---------------------------------------------------------------------------
# The following helpers are **not required** to answer the main question but
# are exported as additional degrees of freedom / decoys for an autonomous
# agent.  They purposefully add surface area to the tool set.
# ---------------------------------------------------------------------------

def list_all_entities() -> List[str]:
    """Return the names of every company / index in the database."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM entities ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_entity_type(name: str) -> Optional[str]:
    """Return the `entity_type` (e.g. "company", "index") for the provided name."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT entity_type FROM entities WHERE name = ?", (name,))
        row = cur.fetchone()
    return None if row is None else row[0]


def list_date_labels_for_year(year: int) -> List[str]:
    """Return every `date_label` that belongs to the specified calendar year."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT date_label FROM date_dim WHERE year = ? ORDER BY iso_date", (year,))
        return [row[0] for row in cur.fetchall()]