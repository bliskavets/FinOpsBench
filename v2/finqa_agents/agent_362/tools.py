import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _connect():
    """Internal helper to get a read-only connection to the SQLite DB."""
    return sqlite3.connect(str(DB_PATH))


def get_total_vehicle_count():
    """
    Return the total number of vehicles currently in the fleet.
    The value is taken from the fleet_category_summary table where category = 'total'.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT vehicle_count FROM fleet_category_summary WHERE category = 'total'"
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Total vehicle count not found in database")
        return int(row[0])


def get_cng_operating_percentage():
    """
    Return the percentage of the fleet that operates on compressed natural gas (CNG).
    The value is stored in the fleet_conversion_stats table with stat_name = 'cng_percentage'.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT stat_value FROM fleet_conversion_stats WHERE stat_name = 'cng_percentage'"
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("CNG percentage statistic not found in database")
        return float(row[0])

# ---------------------------------------------------------------------------
# Additional (non-essential) helper tools – may or may not be useful for solving
# the main question. They provide extra information that an agent might explore.
# ---------------------------------------------------------------------------

def get_vehicle_count_by_category(category: str):
    """
    Return the vehicle count for a specified business line (e.g., 'residential').
    Category lookup is case-insensitive.
    """
    category_lower = category.strip().lower()
    with _connect() as conn:
        cur = conn.execute(
            "SELECT vehicle_count FROM fleet_category_summary WHERE lower(category) = ?",
            (category_lower,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Vehicle count for category '{category}' not found")
        return int(row[0])


def get_average_age_by_category(category: str):
    """
    Return the average age (in years) of vehicles for the specified business line.
    Category lookup is case-insensitive.
    """
    category_lower = category.strip().lower()
    with _connect() as conn:
        cur = conn.execute(
            "SELECT average_age FROM fleet_category_summary WHERE lower(category) = ?",
            (category_lower,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Average age for category '{category}' not found")
        return int(row[0])