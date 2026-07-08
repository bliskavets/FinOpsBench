import sqlite3
import re
from typing import List, Dict

"""
 tools_augmented.py
 ------------------
 A richer set of abstractions on top of the **augmented** synthetic_finance.db
 produced by `synthetic_db_generator_augmented.py`.

 Design goals
 ============
 1. Force the agent to reason in several hops (plan ➜ activity list ➜ pick year ➜
    fetch raw values ➜ parse ➜ compute).
 2. Hide direct SQL behind narrowly-scoped helpers; every public function is a
    *tool* that can be exposed to an LLM.
 3. Leave plenty of irrelevant information in the database so that the agent
    must identify the correct path on its own.

 Public tools listed at the bottom are what the evaluation harness will expose.
 They must therefore:
     • accept / return JSON-serialisable primitives (str, int, float, list, dict)
     • be stateless across calls
"""

DB_PATH = "synthetic_finance.db"  # default file name expected by the rest of the env

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _open_ro_db():
    """Open the SQLite database in *read-only* mode and return the connection."""
    # URI notation allows us to enforce read-only access
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools — intended for direct LLM use
# ---------------------------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return every plan name present in the `plans` table, ordered alphabetically."""
    con = _open_ro_db()
    try:
        cur = con.cursor()
        cur.execute("SELECT plan_name FROM plans ORDER BY plan_name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        con.close()


def get_activity_ids_by_plan_and_type(plan_name: str, activity_type: str) -> List[Dict]:
    """Return a list of activity IDs for a given plan and activity type.

    Each dictionary contains:
        {"activity_id": int, "disclosure_year": int}

    Example:
        >>> get_activity_ids_by_plan_and_type("Deferred Stock Unit Plan", "forfeited")
        [{'activity_id': 7, 'disclosure_year': 2013}, {'activity_id': 8, 'disclosure_year': 2012}]
    """
    con = _open_ro_db()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT pa.activity_id, pa.disclosure_year
            FROM plan_activity pa
            JOIN plans p ON p.plan_id = pa.plan_id
            WHERE p.plan_name = ? AND pa.activity_type = ?
            ORDER BY pa.disclosure_year DESC;
            """,
            (plan_name, activity_type),
        )
        return [
            {"activity_id": row[0], "disclosure_year": row[1]} for row in cur.fetchall()
        ]
    finally:
        con.close()


def get_units_string_by_activity_id(activity_id: int) -> str:
    """Return the raw `units_raw` string for a specific activity ID."""
    con = _open_ro_db()
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT units_raw FROM plan_activity WHERE activity_id = ? LIMIT 1;",
            (activity_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Activity ID {activity_id} not found.")
        return row[0]
    finally:
        con.close()


def get_fair_value_string_by_activity_id(activity_id: int) -> str:
    """Return the raw `fair_value_raw` string for a specific activity ID."""
    con = _open_ro_db()
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT fair_value_raw FROM plan_activity WHERE activity_id = ? LIMIT 1;",
            (activity_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Activity ID {activity_id} not found.")
        return row[0]
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Parsing & arithmetic helpers (also usable as tools)
# ---------------------------------------------------------------------------

def parse_absolute_thousand_units(units_string: str) -> int:
    """Extract the *absolute* number of units (thousands) from a disclosure cell."""
    numbers = re.findall(r"-?\d+", units_string)
    for n in numbers:
        val = abs(int(n))
        if val != 0:
            return val
    raise ValueError(f"Unable to parse units from: {units_string}")


def parse_fair_value_as_float(fv_string: str) -> float:
    """Convert a weighted-average grant-date fair-value field to float."""
    match = re.search(r"\d+\.\d+|\d+", fv_string)
    if not match:
        raise ValueError(f"No numeric value found in fair-value string: {fv_string}")
    return float(match.group())


def compute_total_value(units_thousands: int, fair_value_per_unit: float) -> float:
    """Return the monetary total = (thousand units) × (fair value)."""
    return units_thousands * fair_value_per_unit


def format_to_two_decimals(value: float) -> str:
    """Utility to produce a string with exactly two decimal points."""
    return f"{value:.2f}"
