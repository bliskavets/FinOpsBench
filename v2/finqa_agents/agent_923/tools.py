import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
Tools module exposing high-level helper functions that an agent can call.
These tools deliberately hide the raw SQL layer – the agent interacts only
with descriptive Python callables that return the data needed to reason
about the task.

Only a **subset** of the tools is actually required to get to the answer,
but extra helper utilities are provided so an agent can pick a multi-hop
solution path.
"""

# The database lives next to this file (created by synthetic_db_generator.py)
_DB_FILE = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a connection to the SQLite database (read-only)."""
    path = db_path or _DB_FILE
    # We still open it in default mode; larger framework may enforce read-only.
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Public tools (visible to the agent) ----------------------------------------
# ---------------------------------------------------------------------------

def list_available_report_dates() -> List[str]:
    """Return a list of all report dates (YYYY-MM-DD) for which we store
    non-trade receivable data. Useful if the agent first wants to explore
    the data space before drilling down to a particular date.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT report_date FROM NonTradeReceivables ORDER BY report_date;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_non_trade_receivable_amount(report_date: str) -> int:
    """Return the non-trade receivable amount (in millions) that is recorded
    for the given report date (format: YYYY-MM-DD).

    Raises:
        ValueError: if the date cannot be found in the database.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT amount_millions FROM NonTradeReceivables WHERE report_date = ?;",
            (report_date,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No non-trade receivable data for date {report_date}")
    return row[0]


def calculate_difference(newer_amount: int, older_amount: int) -> int:
    """Calculate the absolute change in millions between two amounts where
    `newer_amount` is the more recent figure and `older_amount` is the
    earlier figure.
    
    This simple arithmetic helper exists so the agent can keep its numerical
    reasoning minimal and chain tool calls instead.
    """
    return newer_amount - older_amount
