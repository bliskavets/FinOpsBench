import os
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
This module exposes high-level, human-readable helper functions ("tools") that an
agent can invoke to retrieve information required to answer questions about pre-
tax catastrophe losses.  The underlying data are stored in the SQLite database
created by ``synthetic_db_generator.py``.  Direct SQL access is *not* provided –
all database interaction is abstracted behind these helper functions.

IMPORTANT:  Each tool focuses on a narrow, well-defined slice of information so
that an agent needs to compose several calls (multi-hop) to solve the overall
problem.
"""

###############################################################################
# Internal helpers                                                             #
###############################################################################

_DB_ENV_VAR = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_db_path() -> Path:
    """Return the path to the SQLite DB.  A env var can override the default."""
    return Path(os.environ.get(_DB_ENV_VAR, _DEFAULT_DB_PATH))


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    db_path = _get_db_path()
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file not found at {db_path.resolve()}. Make sure to run "
            "synthetic_db_generator.py before using the tools."
        )
    # Opening in read-only mode is a good practice for tool safety
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Public tools                                                                #
###############################################################################

def get_all_years_with_catastrophe_losses() -> List[int]:
    """Return a list of every calendar year for which catastrophe loss data exist.

    Example output: [2013, 2014, 2015, 2016, 2017]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM catastrophe_losses ORDER BY year ASC")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_pre_tax_catastrophe_loss(year: int) -> Optional[float]:
    """Return the pre-tax catastrophe loss (in million USD) for the given year.

    If the year is not present in the database, the function returns ``None``.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pre_tax_loss_million FROM catastrophe_losses WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else row[0]


# A convenience wrapper that *might* help an agent but still keeps the problem
# multi-hop, because the agent must make another call (per year) to retrieve
# the actual losses.

def get_most_recent_years(n: int) -> List[int]:
    """Return the *n* most recent years for which we have catastrophe data.

    Years are returned in descending order (most recent first).  The underlying
    data are *not* returned – the agent still needs to query them separately.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM catastrophe_losses ORDER BY year DESC LIMIT ?", (n,)
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]