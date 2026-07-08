import sqlite3
from pathlib import Path
from typing import Optional

# -----------------------------------------------------------------------------
# tools.py
# -----------------------------------------------------------------------------
# Lightweight helper abstractions that sit on top of the synthetic_finance.db
# database created by ``synthetic_db_generator.py``.  An *agent* (or any Python
# caller) uses these helpers instead of talking SQL directly.  Each helper
# focuses on a single, human-meaningful data request so that multi-step
# reasoning chains are naturally encouraged.
# -----------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _open_connection(db_path: Optional[Path] = None):
    """Open a read-only connection to the SQLite database.

    Parameters
    ----------
    db_path : pathlib.Path or None, optional
        Path to the SQLite file.  If *None*, the default location
        ``synthetic_finance.db`` (in the current working directory) is used.
    """
    db_file = db_path or _DEFAULT_DB_PATH
    if not db_file.exists():
        raise FileNotFoundError(
            f"Expected SQLite file at {db_file.resolve()} – did you run the "
            "database generator?"
        )
    # URI format with query string forces the connection to be read-only.
    uri = f"file:{db_file.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_share_based_compensation_net(year: int, db_path: Optional[Path] = None) -> float:
    """Return the *net-of-tax* share-based compensation expense for *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2011, 2012, …).
    db_path : pathlib.Path or None, optional
        Custom path to the SQLite file.  Normally omitted.

    Returns
    -------
    float
        Dollars in *millions* exactly as stored in the database.
    """
    query = """
        SELECT total_expense_net
        FROM   share_based_compensation
        WHERE  year = ?;
    """
    with _open_connection(db_path) as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-of-tax data for year {year} in database.")
        return float(row[0])


# -----------------------------------------------------------------------------
# TOOL 2 (not strictly necessary but realistic – included for potential traps)
# -----------------------------------------------------------------------------

def get_share_based_compensation_pre_tax(year: int, db_path: Optional[Path] = None) -> float:
    """Return the *pre-tax* share-based compensation expense for *year*.

    Although not required for the current analytical question, this companion
    utility is provided to imitate a real data API and demonstrate how agents
    might become distracted by superfluous information.
    """
    query = """
        SELECT total_expense_pre
        FROM   share_based_compensation
        WHERE  year = ?;
    """
    with _open_connection(db_path) as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No pre-tax data for year {year} in database.")
        return float(row[0])
