import sqlite3
from pathlib import Path
from typing import Optional

_DB_DEFAULT_PATH = Path("synthetic_finance.db")

###############################################################################
# Helper: internal DB reader (not exposed as a tool)
###############################################################################

def _fetch_obligation(year: int, obligation_type: str, db_path: Optional[Path] = None) -> int:
    """Return the obligation figure (in USD millions) for *year* and *obligation_type*.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2015).
    obligation_type : str
        Either "ABO" (accumulated benefit obligation) or "PBO" (projected benefit obligation).
    db_path : Optional[Path]
        Path to the SQLite database.  Defaults to ``synthetic_finance.db`` in the
        current working directory.

    Returns
    -------
    int
        Amount in millions of USD.
    """
    path = Path(db_path or _DB_DEFAULT_PATH)
    if not path.exists():
        raise FileNotFoundError(f"SQLite database not found at {path.resolve()}")

    query = (
        "SELECT amount_million FROM pension_obligations "
        "WHERE year = ? AND obligation_type = ?;"
    )

    with sqlite3.connect(path) as conn:
        cur = conn.execute(query, (year, obligation_type))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for year={year}, obligation_type='{obligation_type}'."
            )
        (amount,) = row
    return int(amount)

###############################################################################
# Public tools (to be consumed by the agent)                               
###############################################################################

def get_accumulated_benefit_obligation(year: int) -> int:
    """Retrieve the accumulated benefit obligation (ABO) in USD millions for the given *year*.

    Example usage:
    >>> get_accumulated_benefit_obligation(2015)
    48
    """
    return _fetch_obligation(year, "ABO")


def get_projected_benefit_obligation(year: int) -> int:
    """Retrieve the projected benefit obligation (PBO) in USD millions for the given *year*.

    Example usage:
    >>> get_projected_benefit_obligation(2015)
    49
    """
    return _fetch_obligation(year, "PBO")