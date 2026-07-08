import sqlite3
from typing import List
import os

# Path to the sqlite database.  The generator always writes to this file name
# (unless the caller overrides it) so we use it as the default.
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

############################################################
# Helper – not exposed as a tool
############################################################

def _get_connection(db_path: str = _DEFAULT_DB_PATH):
    """Return a read-only sqlite3 connection to the synthetic finance DB."""
    # The uri mode with immutable=1 mounts the file read-only which is safer.
    uri = f"file:{db_path}?immutable=1"
    return sqlite3.connect(uri, uri=True)

############################################################
# TOOLS
############################################################

def list_years_with_tax_rate(db_path: str = _DEFAULT_DB_PATH) -> List[int]:
    """
    Return a list of the fiscal years for which an effective income tax rate on
    continuing operations is available in the dataset.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM effective_income_tax_rates ORDER BY year")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_effective_tax_rate(year: int, db_path: str = _DEFAULT_DB_PATH) -> float:
    """
    Given a fiscal year (e.g. 2012), return the corresponding effective income
    tax rate on continuing operations.  The value is returned as a raw number –
    e.g. 74.0 represents 74%.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate FROM effective_income_tax_rates WHERE year = ?", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No effective tax rate found for year {year}")
    return float(row[0])


def compute_average(values: List[float]) -> float:
    """
    Compute the arithmetic mean of the supplied numeric values.  The caller can
    use this helper to average rates obtained through other tools.
    """
    if not values:
        raise ValueError("compute_average() requires at least one value")
    return sum(values) / len(values)
