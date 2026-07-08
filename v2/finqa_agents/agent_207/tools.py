import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path("synthetic_finance.db")  # default location; test harness will generate the DB here


def _get_connection():
    """Helper that returns a read-only SQLite connection to the synthetic DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH.resolve()}'. Did you run synthetic_db_generator.py?"
        )
    # SQLite URI that opens the DB read-only to prevent agents from mutating state
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Tools available to the agent
# -----------------------------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return a list with the names of all acquisitions found in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT target_name FROM acquisitions ORDER BY target_name ASC")
        return [row[0] for row in cur.fetchall()]


def get_total_purchase_price(acquisition_name: str) -> float:
    """Given the name of an acquisition target, return the aggregate consideration in USD thousands.

    Parameters
    ----------
    acquisition_name: str
        The exact name of the company acquired (case-insensitive match).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_price_usd
            FROM acquisitions
            WHERE LOWER(target_name) = LOWER(?)
            """,
            (acquisition_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Acquisition '{acquisition_name}' not found in database.")
        return float(row[0])


def get_component_amount(acquisition_name: str, component_name: str) -> float:
    """Return the dollar amount attributed to a specific consideration component for a given acquisition.

    Both arguments are matched case-insensitively.  Amounts are expressed in USD thousands.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cc.amount_usd
            FROM consideration_components cc
            JOIN acquisitions a ON a.id = cc.acquisition_id
            WHERE LOWER(a.target_name) = LOWER(?)
              AND LOWER(cc.component_name) = LOWER(?)
            """,
            (acquisition_name, component_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Component '{component_name}' for acquisition '{acquisition_name}' not found."
            )
        return float(row[0])


# Convenience alias specifically for this task

def get_cash_amount_for_acquisition(acquisition_name: str) -> float:
    """Shortcut to obtain the cash portion of a given acquisition's consideration (USD thousands)."""
    return get_component_amount(acquisition_name, "cash")