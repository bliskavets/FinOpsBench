import argparse
import sqlite3
from pathlib import Path
from typing import List, Dict

# Default path to the database that synthetic_db_generator.py creates
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance database."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Make sure to run synthetic_db_generator.py first."
        )

    # Open the database in read-only mode to prevent accidental writes from tools
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  Lease-specific tooling
# ---------------------------------------------------------------------------

def list_capital_lease_years() -> List[str]:
    """Return a list of all year buckets that have capital lease payment disclosures."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM capital_lease_payments ORDER BY year;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_capital_lease_payment(year: str) -> float:
    """Return the disclosed capital lease payment amount (in millions) for a given year bucket."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM capital_lease_payments WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No capital lease disclosure found for year bucket '{year}'.")
        return float(row[0])
    finally:
        conn.close()


def get_category_percentage(category: str) -> float:
    """Return the percentage (e.g. 94.0 for 94%) of capital lease payments related to the given category."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT percentage FROM lease_percentages WHERE category = ?;",
            (category.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No percentage information found for category '{category}'.")
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
#  A convenience helper (not strictly needed but might be handy for agents)
# ---------------------------------------------------------------------------

def get_all_capital_lease_payments() -> Dict[str, float]:
    """Return a mapping {year_bucket: amount_millions}."""
    years = list_capital_lease_years()
    return {y: get_capital_lease_payment(y) for y in years}


# If executed directly, demonstrate that the tools work.
if __name__ == "__main__":
    print("Available year buckets:", list_capital_lease_years())
    print("Payments per year:", get_all_capital_lease_payments())
    print(
        "Locomotive percentage:",
        get_category_percentage("locomotives"),
    )