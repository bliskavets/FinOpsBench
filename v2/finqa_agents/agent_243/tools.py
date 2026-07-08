"""tools.py

Human-readable, safe helper functions that allow an agent to retrieve the
figures needed to compute net income for a given year.  Internally they query
an SQLite database that was produced by `synthetic_db_generator.py`.  No direct
SQL access is exposed to the agent – only semantically-meaningful functions.

Answering the question (What is the net income reported in 2008, in millions?)
requires at least two hops:
    1. Call `get_diluted_eps(year=2008)` to obtain the diluted EPS figure.
    2. Call `get_weighted_avg_diluted_shares(year=2008)` to obtain the share
       count in millions.
The agent must then multiply those two numbers to arrive at net income.
"""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import List

# Default path where the synthetic DB is stored.  The test harness and the agent
# will ensure the DB exists at this location before importing the tools.
_DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _open_db(db_path: Path | str = _DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # Opening in read-only mode prevents accidental writes.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------  PUBLIC TOOL FUNCTIONS  --------------------- #

def get_diluted_eps(year: int) -> float:
    """Return the diluted earnings-per-share (EPS) for the specified year.

    Parameters
    ----------
    year : int
        Calendar year for which diluted EPS is requested.

    Returns
    -------
    float
        Diluted EPS figure (could be negative if the company reported a loss).
    """
    with _open_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT diluted FROM earnings_per_share WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No EPS data available for year {year}.")
        return float(row[0])


def get_weighted_avg_diluted_shares(year: int) -> float:
    """Return the weighted-average diluted share count (in millions) for a year.

    The value is already expressed in millions of shares, so multiplying it by
    EPS will yield net income in millions.
    """
    with _open_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT diluted_shares_mil FROM share_counts WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No share-count data available for year {year}.")
        return float(row[0])


# (Optional) helper to give the agent context about available years. Not
# strictly necessary to solve the task but useful for exploration.

def list_available_years() -> List[int]:
    """Return the list of fiscal years for which financial data is present."""
    with _open_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM earnings_per_share ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]


# If executed directly, run a small self-test (will not be invoked by the
# evaluation harness but helps during development).
if __name__ == "__main__":
    y = 2008
    eps = get_diluted_eps(y)
    shares = get_weighted_avg_diluted_shares(y)
    income = eps * shares
    print(f"Diluted EPS {y}: {eps}; Diluted shares {shares}M; Net income: {income:.1f}M")