import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Shared helpers – internal use only
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Optional[Path] = None):
    """Return a read-only SQLite connection to the augmented synthetic DB."""
    path = db_path or _DEFAULT_DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic finance DB not found at {path.resolve()}. Did you run the generator?"
        )
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------


def search_obligation_types(keyword: str) -> List[Dict[str, str]]:
    """Search obligation categories whose *display_name* contains the given
    *keyword* (case-insensitive).

    Returns a list of dictionaries, each with keys ``code`` and ``display_name``.
    The list is sorted alphabetically by *display_name*.
    """
    kw_like = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT code, display_name
            FROM obligation_types
            WHERE lower(display_name) LIKE ?
            ORDER BY display_name ASC
            """,
            (kw_like,),
        ).fetchall()
    return [{"code": r[0], "display_name": r[1]} for r in rows]


def list_years_with_balance(code: str) -> List[int]:
    """Return a list of *years* for which we have any balance record (regardless
    of date) for the obligation type identified by *code*.  Years are returned
    in descending order."""
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT substr(balance_date, 1, 4) * 1 AS yr
            FROM obligation_balances ob
            JOIN obligation_types ot ON ot.id = ob.obligation_type_id
            WHERE ot.code = ?
            ORDER BY yr DESC
            """,
            (code,),
        ).fetchall()
    return [int(r[0]) for r in rows]


def get_december31_balance(code: str, year: int) -> float:
    """Return the *December-31* balance (in millions) for the specified
    obligation *code* and *year*.

    Raises ``ValueError`` if the record is not found.
    """
    target_date = f"{year}-12-31"
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT balance_millions
            FROM obligation_balances ob
            JOIN obligation_types ot ON ot.id = ob.obligation_type_id
            WHERE ot.code = ? AND ob.balance_date = ?
            """,
            (code, target_date),
        ).fetchone()
    if row is None:
        raise ValueError(
            f"No December-31 balance found for obligation '{code}' in year {year}."
        )
    return float(row[0])


def get_june30_balance(code: str, year: int) -> float:
    """Return the *June-30* (mid-year) balance for the specified obligation and
    year.  Primarily provided for completeness – not all questions require it.
    Raises ``ValueError`` if the record does not exist.
    """
    target_date = f"{year}-06-30"
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT balance_millions
            FROM obligation_balances ob
            JOIN obligation_types ot ON ot.id = ob.obligation_type_id
            WHERE ot.code = ? AND ob.balance_date = ?
            """,
            (code, target_date),
        ).fetchone()
    if row is None:
        raise ValueError(
            f"No June-30 balance found for obligation '{code}' in year {year}."
        )
    return float(row[0])


def average(numbers: List[float]) -> float:
    """Utility tool that returns the arithmetic mean of a list of numeric
    values.  Provided so an agent can off-load the computation instead of
    implementing math logic itself."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(numbers) / len(numbers)
