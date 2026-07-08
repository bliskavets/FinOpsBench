"""Tools for interacting with the synthetic finance database.
Each tool is a thin, human-readable abstraction that can be called by an
agent.  The tools purposely expose *only* high-level functionality so that
an agent needs to compose several of them (multi-hop) to arrive at the
final answer.
"""

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper – runs a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ===========================================================================
#                       PUBLICLY EXPOSED TOOLS
# ===========================================================================


def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of fiscal years for which DSO information exists."""
    rows = _run_query("SELECT fiscal_year FROM dso ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_dso_for_year(year: int) -> int:
    """Fetch the Days Sales Outstanding (DSO) value for the specified year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2006).

    Returns
    -------
    int
        DSO in days for the given fiscal year.
    """
    rows = _run_query("SELECT dso_days FROM dso WHERE fiscal_year = ?;", (year,))
    if not rows:
        raise ValueError(f"No DSO information found for fiscal year {year}.")
    return rows[0][0]


def calculate_difference(newer_value: int, older_value: int) -> int:
    """Return the arithmetic difference *newer_value − older_value*.

    The tool is intentionally generic so that an agent has to obtain the two
    components first and then call this helper.
    """
    return newer_value - older_value


def get_average_dso() -> float:  # Decoy / extra information
    """Return the average DSO across all fiscal years in the table.

    This tool is *not* required to solve the main task but provides
    additional information that could potentially distract a model.
    """
    rows = _run_query("SELECT AVG(dso_days) FROM dso;")
    return rows[0][0] if rows else 0.0
