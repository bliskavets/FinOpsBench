import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn(db_path: Optional[Path] = None):
    """Internal helper to open a read-only SQLite connection."""
    path = Path(db_path) if db_path else _DB_PATH
    # The URI trick with mode=ro makes the connection fail loudly if the DB is absent.
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def get_cumulative_return_value(entity: str, date: str, db_path: Optional[str] = None) -> float:
    """
    Retrieve the cumulative return index (value of a hypothetical $100 investment)
    for a given *entity* on a particular *date*.

    Parameters
    ----------
    entity : str
        The name of the company / index. The search is case-insensitive.
    date : str
        Date in the format "MM/DD/YYYY" (e.g. "12/31/2015").
    db_path : str, optional
        Custom path to the SQLite database.  Omitting this argument will make
        the tool look for a file named ``synthetic_finance.db`` located next to
        this tools module.

    Returns
    -------
    float
        The cumulative return index.  For example, 160.61 means the initial
        $100 investment grew to $160.61.
    """
    entity_norm = entity.lower().strip()

    with _open_conn(db_path) as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM cumulative_returns
            WHERE entity = ? AND date = ?
            """,
            (entity_norm, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative-return figure found for entity='{entity}' and date='{date}'."
            )
        return float(row[0])


def percentage_change(start_value: float, end_value: float, precision: int = 2) -> str:
    """
    Compute the percentage change from *start_value* to *end_value*.

    The function returns a string already formatted with the requested number of
    decimal places followed by the percent sign so that agents can directly use
    the result in the final answer.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute percentage change")

    pct = (end_value - start_value) / start_value * 100.0
    return f"{pct:.{precision}f}%"


__all__ = [
    "get_cumulative_return_value",
    "percentage_change",
]