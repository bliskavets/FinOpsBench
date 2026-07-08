import sqlite3
from pathlib import Path
from typing import List, Union

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

#####################################################################
# Helper functions (internal – not exposed as tools)                #
#####################################################################

def _fetch_single_value(query: str, params: tuple) -> Union[int, float, str, None]:
    """Execute a SQL query that is expected to return a single value."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database not found at {DB_PATH}. Make sure the synthetic_db_generator.py script was executed first."
        )
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

#####################################################################
# Public tool functions – THESE ARE THE TOOLS THE AGENT CAN USE     #
#####################################################################

def list_available_acquisitions() -> List[str]:
    """Return a list with the names of all acquisitions recorded in the database."""
    if not DB_PATH.exists():
        return []
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM acquisitions ORDER BY id")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_aggregate_purchase_price_million(acquisition_name: str) -> float:
    """Return the aggregate purchase price (in millions of dollars) for a given acquisition."""
    value = _fetch_single_value(
        "SELECT purchase_price_million FROM acquisitions WHERE name = ?",
        (acquisition_name,),
    )
    if value is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found in the database.")
    return float(value)


def get_committed_site_count(acquisition_name: str) -> int:
    """Return the maximum number of sites/towers covered by the acquisition contract (committed sites)."""
    value = _fetch_single_value(
        "SELECT committed_sites FROM acquisitions WHERE name = ?",
        (acquisition_name,),
    )
    if value is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found in the database.")
    return int(value)


def million_to_dollars(amount_in_millions: float) -> float:
    """Utility conversion: turn millions of dollars into dollars (1 million -> 1_000_000)."""
    return amount_in_millions * 1_000_000.0


def compute_unit_cost(total_dollars: float, site_count: int) -> float:
    """Compute raw cost per tower (in dollars) given total cost and site count."""
    if site_count == 0:
        raise ZeroDivisionError("Number of sites must be greater than zero to compute unit cost.")
    return total_dollars / site_count


def format_cost_for_reporting(unit_cost_dollars: float) -> int:
    """Format the cost according to the company reporting convention (multiply by 10 and round)."""
    return int(round(unit_cost_dollars * 10))
