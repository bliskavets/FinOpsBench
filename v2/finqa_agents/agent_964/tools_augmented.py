import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – obtain a read-only connection to the augmented DB.
# ---------------------------------------------------------------------------

def _get_connection():
    # We purposefully keep isolation_level=None (autocommit) because we only
    # perform read-only queries in these helper tools.
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools an agent can call.
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of fiscal years present in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT fiscal_year FROM property_stats")
        years = [row[0] for row in cur.fetchall()]
    return sorted(years)


def list_property_types() -> List[str]:
    """Return all property type names that exist in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM property_types ORDER BY name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_property_type_id(property_type_name: str) -> int:
    """Return the internal numeric ID for a given property type name.

    A return value of 0 means the property type is unknown to the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM property_types WHERE LOWER(name) = LOWER(?)",
            (property_type_name,),
        )
        row = cur.fetchone()
    return row[0] if row else 0


def get_properties_count(property_type_name: str, fiscal_year: int) -> int:
    """Return the number_of_properties for *one* (property_type, fiscal_year) row.

    Returns 0 if no matching row exists – the caller must check for that.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ps.number_of_properties
            FROM property_stats AS ps
            JOIN property_types AS pt ON ps.property_type_id = pt.id
            WHERE LOWER(pt.name) = LOWER(?) AND ps.fiscal_year = ?
            """,
            (property_type_name, fiscal_year),
        )
        row = cur.fetchone()
    return row[0] if row else 0


def get_total_properties_for_year(fiscal_year: int) -> int:
    """Return the sum of number_of_properties across *all* property types for that year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT SUM(number_of_properties) FROM property_stats WHERE fiscal_year = ?",
            (fiscal_year,),
        )
        row = cur.fetchone()
    return row[0] if row and row[0] is not None else 0

# ---------------------------------------------------------------------------
# Convenience utilities (still considered tools because they directly help with
# the computation the agent must perform).
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Return a formatted percentage string rounded to the specified decimals."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage.")
    pct = round(numerator / denominator * 100, decimals)
    # Match formatting used in the disclosure.
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Noise / distractor tools – perfectly valid helpers but irrelevant for the
# *current* question.  Their purpose is to enlarge the tool set.
# ---------------------------------------------------------------------------

def get_latest_fiscal_year() -> int:
    """Return the most recent fiscal year in the database (e.g. 2019)."""
    years = list_available_fiscal_years()
    return max(years) if years else 0


def get_average_properties_per_type(property_type_name: str) -> float:
    """Return the average number_of_properties for a property type across all years."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(number_of_properties)
            FROM property_stats AS ps
            JOIN property_types AS pt ON pt.id = ps.property_type_id
            WHERE LOWER(pt.name) = LOWER(?)
            """,
            (property_type_name,),
        )
        row = cur.fetchone()
    return row[0] if row and row[0] is not None else 0.0