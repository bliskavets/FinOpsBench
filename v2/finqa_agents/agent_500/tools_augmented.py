"""
Augmented Tools Library
=======================
A suite of high-level helper functions that provide an abstraction layer on
 top of the *augmented* synthetic database created by
 `synthetic_db_generator_augmented.py`.

These tools are the **only** interface an agent is allowed to use for data
 retrieval.  They deliberately expose information in small, composable
 chunks so that solving the task requires chaining several tool calls.
"""

from functools import lru_cache
import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not visible to the agent)                                 #
###############################################################################

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)

###############################################################################
# Publicly exposed tools                                                      #
###############################################################################

# ---------------------------------------------------------------------------
# Discovery utilities                                                         
# ---------------------------------------------------------------------------

def list_all_instruments() -> List[Tuple[int, str, str]]:
    """Return a list of all instruments.

    Each tuple contains: (id, name, debt_type).
    """
    con = _get_connection()
    cur = con.cursor()
    cur.execute("SELECT id, name, debt_type FROM instruments ORDER BY id;")
    return cur.fetchall()


def filter_instruments_by_debt_type(debt_type: str) -> List[int]:
    """Return instrument IDs that match *debt_type*.

    Parameters
    ----------
    debt_type : str
        Either "non-recourse" or "recourse" (case insensitive).
    """
    dt = debt_type.lower()
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        "SELECT id FROM instruments WHERE LOWER(debt_type) = ? ORDER BY id;", (dt,)
    )
    return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Maturity-level queries                                                      
# ---------------------------------------------------------------------------

def list_unique_maturity_labels() -> List[str]:
    """Return all distinct maturity labels that appear in the schedule."""
    con = _get_connection()
    cur = con.cursor()
    cur.execute("SELECT DISTINCT maturity_label FROM maturity_schedule;")
    return [row[0] for row in cur.fetchall()]


def get_maturity_amounts_for_instrument(instrument_id: int) -> Dict[str, float]:
    """Return a mapping {maturity_label: amount} for one instrument."""
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        """
        SELECT maturity_label, amount_millions
        FROM maturity_schedule
        WHERE instrument_id = ?;
        """,
        (instrument_id,),
    )
    return {label: amt for label, amt in cur.fetchall()}


def get_aggregate_amount_for_debt_type_and_maturity(
    debt_type: str, maturity_label: str
) -> float:
    """Sum *amount_millions* for all instruments of *debt_type* at one label."""
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        """
        SELECT SUM(ms.amount_millions)
        FROM maturity_schedule AS ms
        JOIN instruments AS ins ON ins.id = ms.instrument_id
        WHERE LOWER(ins.debt_type) = ? AND ms.maturity_label = ?;
        """,
        (debt_type.lower(), maturity_label),
    )
    result = cur.fetchone()[0]
    return float(result or 0.0)


def get_total_debt_for_debt_type(debt_type: str) -> float:
    """Return total outstanding amount for a given *debt_type*."""
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        """
        SELECT SUM(ms.amount_millions)
        FROM maturity_schedule AS ms
        JOIN instruments AS ins ON ins.id = ms.instrument_id
        WHERE LOWER(ins.debt_type) = ?;
        """,
        (debt_type.lower(),),
    )
    total = cur.fetchone()[0]
    return float(total or 0.0)

# ---------------------------------------------------------------------------
# Helper that determines what counts as "current"                            
# ---------------------------------------------------------------------------

def identify_current_maturity_labels(as_of_year: int) -> List[str]:
    """Identify maturity buckets considered *current* as of the fiscal year-end.

    Debt maturing in the calendar year immediately following *as_of_year*
    is treated as current.
    """
    current_year = as_of_year + 1
    labels = list_unique_maturity_labels()
    return [lbl for lbl in labels if lbl.isdigit() and int(lbl) == current_year]

# ---------------------------------------------------------------------------
# Extra (distractor) tools                                                    
# ---------------------------------------------------------------------------

def get_average_interest_rate() -> float:
    """Return the weighted average interest rate on borrowings (3.24%)."""
    return 3.24


def get_total_recourse_debt() -> float:
    """Return total outstanding *recourse* debt (for distraction purposes)."""
    return get_total_debt_for_debt_type("recourse")
