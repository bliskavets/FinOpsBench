import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper (private) – open connection.  Agents cannot call this directly.
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None):
    """Return a read-only SQLite connection to the finance DB."""
    if db_path is None:
        db_path = DB_PATH
    # open in read only mode for additional safety
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools – these are the only entry points exposed to the agent.
# Each tool is deliberately limited in scope so that the agent needs to 
# compose several calls (multi-hop) to reach the final answer.
# ---------------------------------------------------------------------------

def get_risk_free_rate(year: int) -> float:
    """Return the risk-free interest rate (in percentage points) for a given year.

    Example: get_risk_free_rate(2016) -> 1.15 (meaning 1.15%)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate FROM risk_free_rates WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No risk-free rate found for year {year}.")
        return float(row[0])

def compute_difference(val_a: float, val_b: float) -> float:
    """Return the absolute difference between two numeric values.

    This generic math helper forces the agent to fetch the two yearly rates
    first and then invoke this tool as a second hop to obtain the variation."""
    return abs(val_a - val_b)
