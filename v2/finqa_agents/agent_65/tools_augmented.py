import sqlite3
from typing import List, Optional

# Default path where the evaluation harness will place the DB
DB_PATH = "synthetic_finance.db"

# -------------------------
# Internal low-level helpers
# -------------------------

def _connect(db_path: str = DB_PATH):
    """Return a SQLite connection (caller is responsible for closing)."""
    return sqlite3.connect(db_path)


def _fetch_one(query: str, params: tuple, db_path: str = DB_PATH) -> Optional[float]:
    """Utility that runs a SELECT returning a single scalar value."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# -------------
# Public tools
# -------------

def list_business_units() -> List[str]:
    """Return the names of all business units present in the database."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM business_units ORDER BY name ASC;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_business_unit_id(name: str) -> int:
    """Look up and return the numeric identifier for a business unit.

    Example:
        >>> get_business_unit_id("CIB Markets")
        2
    """
    row = _fetch_one(
        "SELECT id FROM business_units WHERE name = ?;",
        (name,),
    )
    if row is None:
        raise ValueError(f"Business unit '{name}' not found in the database.")
    return int(row)


def get_firm_metric(year: int, metric: str) -> float:
    """Retrieve a firm-level metric (i.e. metric without BU context) for a given year.

    Example metrics include: "net_interest_income_managed", "total_assets", etc.
    """
    value = _fetch_one(
        """
        SELECT value FROM firm_metrics
        WHERE year = ? AND metric = ?
        LIMIT 1;
        """,
        (year, metric),
    )
    if value is None:
        raise ValueError(f"Metric '{metric}' for year {year} not found.")
    return float(value)


def get_annual_metric(year: int, business_unit_id: int, metric: str) -> float:
    """Retrieve a BU-specific metric for the requested year.

    For instance, Net Interest Income for the CIB Markets unit in 2016 can be
    obtained by first resolving the BU id and then calling:
        get_annual_metric(2016, cib_id, "net_interest_income")
    """
    value = _fetch_one(
        """
        SELECT value FROM annual_metrics
        WHERE year = ? AND business_unit_id = ? AND metric = ?
        LIMIT 1;
        """,
        (year, business_unit_id, metric),
    )
    if value is None:
        raise ValueError(
            f"Metric '{metric}' for BU id {business_unit_id} in year {year} not found."
        )
    return float(value)


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` formatted as a percentage string with the requested precision.

    The function raises ZeroDivisionError if *whole* is zero.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage when divisor is zero.")
    pct = round((part / whole) * 100, decimals)
    return f"{pct}%"

# --------------------
# Distraction utilities
# --------------------

def get_random_financial_fact() -> str:
    """Return a random (irrelevant) fun fact to distract naive agents."""
    import random

    facts = [
        "JPMorgan Chase traces its origins to 1799.",
        "The bank's head-office is located at 383 Madison Avenue, NYC.",
        "JPMorgan Chase is one of America's Big Four banks.",
        "The firm's stock ticker is JPM.",
    ]
    return random.choice(facts)
