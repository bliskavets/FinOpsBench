"""tools_augmented.py
A richer toolset that works with the **augmented** synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The schema is now normalised:
    business_line(id, name)
    fleet_metric(id, business_line_id, metric_date, metric_type, metric_value)

The goal-oriented tools expose just enough abstraction to retrieve vehicle
counts (metric_type = "num_vehicles") and to compute ratios.  Several auxiliary
/ decoy tools are included to increase the branching factor for an agent.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Configuration & low-level helpers (NOT exposed to agents)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default path expected by the generators


def _get_connection(path: str = DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection (read-only by convention)."""
    # check_same_thread=False → safe if multiple threads access the same handle
    return sqlite3.connect(path, check_same_thread=False)


def _business_line_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM business_line WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown business line: {name!r}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Primary tools (useful for the correct reasoning chain)
# ---------------------------------------------------------------------------

def list_all_reporting_dates() -> List[str]:
    """Return every distinct `metric_date` available in the DB (ISO YYYY-MM-DD)."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT DISTINCT metric_date FROM fleet_metric ORDER BY metric_date;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_business_lines() -> List[str]:
    """Return the names of all business lines for which any metrics exist."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT name FROM business_line ORDER BY id;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_vehicle_count(business_line: str, as_of_date: str) -> int:
    """Return the *num_vehicles* for the specified business line on the given date.

    Args:
        business_line: Exact name as stored in the DB (case-insensitive tolerated).
        as_of_date:    ISO date string (YYYY-MM-DD).  Must match an entry in the DB.

    Raises:
        ValueError if no such record exists.
    """
    conn = _get_connection()
    try:
        bl_id = _business_line_id(conn, business_line)
        cur = conn.execute(
            """
            SELECT metric_value
            FROM fleet_metric
            WHERE business_line_id = ?
              AND metric_date      = ?
              AND metric_type      = 'num_vehicles';
            """,
            (bl_id, as_of_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No vehicle count for business_line={business_line!r} on date={as_of_date!r}")
        return int(row[0])
    finally:
        conn.close()


def compute_ratio(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute the ratio with the requested precision and return it as a human string.

    The formatting removes a trailing ".0" for integers when decimals == 1.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    ratio = numerator / denominator
    formatted = f"{ratio:.{decimals}f}"
    if formatted.endswith(".0"):
        formatted = formatted[:-2]
    return formatted

# ---------------------------------------------------------------------------
# Auxiliary / decoy tools (increase search space for agents)
# ---------------------------------------------------------------------------

def get_average_age(business_line: str, as_of_date: str) -> float:
    """Return *avg_age* for the specified line and date.  Not needed for the target task."""
    conn = _get_connection()
    try:
        bl_id = _business_line_id(conn, business_line)
        cur = conn.execute(
            """
            SELECT metric_value
            FROM fleet_metric
            WHERE business_line_id = ?
              AND metric_date      = ?
              AND metric_type      = 'avg_age';
            """,
            (bl_id, as_of_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No average-age record found.")
        return float(row[0])
    finally:
        conn.close()


def list_metrics_for_business(business_line: str, as_of_date: str) -> Dict[str, float]:
    """Return a mapping of {metric_type: metric_value} for the given line and date."""
    conn = _get_connection()
    try:
        bl_id = _business_line_id(conn, business_line)
        cur = conn.execute(
            """
            SELECT metric_type, metric_value
            FROM fleet_metric
            WHERE business_line_id = ? AND metric_date = ?;
            """,
            (bl_id, as_of_date),
        )
        return {mtype: mval for mtype, mval in cur.fetchall()}
    finally:
        conn.close()


def get_co2_emissions(business_line: str, as_of_date: str) -> float:
    """Return the CO₂ emissions (kg) metric if present – purely distractor content."""
    conn = _get_connection()
    try:
        bl_id = _business_line_id(conn, business_line)
        cur = conn.execute(
            """
            SELECT metric_value
            FROM fleet_metric
            WHERE business_line_id = ?
              AND metric_date      = ?
              AND metric_type      = 'co2_kg';
            """,
            (bl_id, as_of_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("CO₂ emissions not recorded for the specified parameters.")
        return float(row[0])
    finally:
        conn.close()
