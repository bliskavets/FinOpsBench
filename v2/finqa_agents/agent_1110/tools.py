import sqlite3
import os
from typing import Optional

# -----------------------------------------------------------------------------
# Tools for querying the synthetic finance database (basic version)
# -----------------------------------------------------------------------------
# These helper functions constitute the *only* way an agent will be able to
# retrieve numeric data from the SQLite database.  Direct SQL access is *not*
# exposed.  Each tool contains a concise human-readable description so that LLM
# agents can decide when and how to use them.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_metric(year: int, metric_exact_name: str) -> Optional[float]:
    """Internal helper: fetch the *exact* metric value for a given year."""
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM yearly_metrics
         WHERE year = ? AND lower(metric) = lower(?)
        """,
        (year, metric_exact_name),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# -----------------------------------------------------------------------------
# Public agent-facing tools
# -----------------------------------------------------------------------------

def get_average_loan_and_lease_receivables(year: int) -> float:
    """Return the *average* loan and lease receivables for the specified year (in billions)."""
    value = _query_metric(year, "average loan and lease receivables")
    if value is None:
        raise ValueError(f"Metric 'average loan and lease receivables' not found for year {year}.")
    return value


def get_automobile_origination_volume(year: int) -> float:
    """Return the automobile origination volume for the specified year (in billions)."""
    value = _query_metric(year, "automobile origination volume")
    if value is None:
        raise ValueError(f"Metric 'automobile origination volume' not found for year {year}.")
    return value
