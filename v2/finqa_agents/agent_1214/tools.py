import sqlite3
import re
from typing import Dict, Tuple, List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------
# Low-level helpers (DB access)
# -----------------------------

def _fetch_row(row_label: str) -> Tuple[str, str]:
    """Return (units, fair_value) strings for the specified row label.
    The function is intentionally narrow: only exact matches are returned so that
    the agent must know the precise label to query.  It opens the database in
    read-only mode each call to avoid sharing state between tool invocations.
    """
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT units, fair_value FROM unit_activity WHERE row_label = ? LIMIT 1;",
            (row_label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Row label '{row_label}' not found in database.")
        return row  # (units, fair_value)
    finally:
        con.close()

# -----------------------------
# Public tools for the agent
# -----------------------------

def get_units_string_for_row(row_label: str) -> str:
    """Return the raw **units** field (string) for a given row in the activity table.
    Example:
        >>> get_units_string_for_row("forfeited")
        "-3 ( 3 )"
    """
    units, _ = _fetch_row(row_label)
    return units


def get_fair_value_string_for_row(row_label: str) -> str:
    """Return the raw **weighted-average grant-date fair value** field (string).
    Example:
        >>> get_fair_value_string_for_row("forfeited")
        "28.99"
    """
    _, fair_value = _fetch_row(row_label)
    return fair_value


def parse_absolute_thousand_units(units_string: str) -> int:
    """Parse a units field and return the absolute number of units (in thousands).
    The raw disclosure stores the value inside a complicated string such as
    "-306 ( 306 )".  This parser extracts the first numeric token and returns its
    absolute magnitude so that both inflows (positive) and outflows (negative)
    can be handled uniformly.
    """
    numbers = re.findall(r"-?\d+", units_string)
    for num in numbers:
        value = abs(int(num))
        if value != 0:
            return value
    raise ValueError(f"Unable to parse any numeric token from: {units_string}")


def parse_fair_value_as_float(fair_value_string: str) -> float:
    """Convert the fair-value field into a floating-point number.
    The raw string can contain dollar signs or other symbols (e.g., "$ 2014").
    We extract the first decimal or integer number encountered.
    """
    match = re.search(r"\d+\.\d+|\d+", fair_value_string)
    if not match:
        raise ValueError(f"No numeric fair value found in: {fair_value_string}")
    return float(match.group())


def compute_total_value(units_thousands: int, fair_value_per_unit: float) -> float:
    """Return the total monetary value (units * fair value).
    The caller is responsible for supplying *thousands* of units.  The function
    multiplies the two quantities and returns the raw float.  Rounding, if
    desired, can be performed by a separate tool or by the agent itself.
    """
    return units_thousands * fair_value_per_unit

# -----------------------------
# Convenience / exploration
# -----------------------------

def list_available_rows() -> List[str]:
    """Return a list of row labels present in the unit_activity table."""
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute("SELECT row_label FROM unit_activity ORDER BY id;")
        return [r[0] for r in cur.fetchall()]
    finally:
        con.close()