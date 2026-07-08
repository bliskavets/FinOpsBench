import sqlite3
from pathlib import Path

"""tools_augmented.py

A richer collection of helper functions ("tools") that expose *abstract* operations
on top of the augmented synthetic_finance.db database.  None of the tools allow
raw SQL to be executed directly; instead, they provide narrowly-scoped, semantic
capabilities that an autonomous agent can chain together to derive the answer.

Some tools are essential to solve the target task (overall growth of Citi from
2010–2015).  Others are deliberately superfluous and exist only to enlarge the
search space and increase the chances of the agent being sidetracked.
"""

DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# INTERNAL UTILITY
# ---------------------------------------------------------------------------

def _get_connection(db_path: Path = DB_PATH):
    """Return a SQLite connection to the synthetic finance database."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# TOOLS – CORE (NEEDED FOR CORRECT ANSWER)
# ---------------------------------------------------------------------------

def lookup_asset_id(symbol: str):
    """Translate a public ticker `symbol` into the internal numeric `asset_id`.

    Parameters
    ----------
    symbol : str
        Ticker symbol, case-insensitive (e.g. "CITI").

    Returns
    -------
    int
        Primary-key value from the assets table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT id FROM assets WHERE symbol = ? COLLATE NOCASE LIMIT 1""",
            (symbol,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown asset symbol '{symbol}'.")
    return int(row[0])


def list_dates_for_asset_id(asset_id: int):
    """Return *all* observation dates available for the specified `asset_id`.

    Dates are returned in ascending (chronological) order.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT date
            FROM cumulative_returns
            WHERE asset_id = ?
            ORDER BY date
            """,
            (asset_id,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_cumulative_return_value(asset_id: int, date: str):
    """Fetch the cumulative total-return figure for `asset_id` on the given `date`."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT return_value
            FROM cumulative_returns
            WHERE asset_id = ? AND date = ?
            LIMIT 1
            """,
            (asset_id, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative-return entry for asset_id={asset_id} on '{date}'."
            )
    return float(row[0])


def calculate_percentage_growth(start_value: float, end_value: float, precision: int = 2):
    """Return formatted percentage growth from `start_value` to `end_value`."""
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute growth.")
    growth = (end_value - start_value) / start_value * 100.0
    return f"{growth:.{precision}f}%"


# ---------------------------------------------------------------------------
# TOOLS – DISTRACTION / AUXILIARY (NOT NEEDED TO ANSWER THE QUESTION)
# ---------------------------------------------------------------------------

def list_assets_by_type(asset_type: str):
    """Return all ticker symbols whose *asset_type* matches the supplied string.

    Intended as a decoy: EQUITY / INDEX / COMMODITY.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT symbol FROM assets WHERE asset_type = ? COLLATE NOCASE ORDER BY symbol",
            (asset_type,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def sample_random_returns_for_asset(symbol: str, n: int = 3):
    """Return up to `n` randomly-selected (date, value) pairs for the given asset.

    Another distraction tool; the returned subset is insufficient to compute the
    full 5-year growth but may look tempting.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        # Resolve symbol → id first (reuse core logic for clarity)
        cur.execute("SELECT id FROM assets WHERE symbol = ? COLLATE NOCASE LIMIT 1", (symbol,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown asset symbol '{symbol}'.")
        asset_id = row[0]

        cur.execute(
            """
            SELECT date, return_value
            FROM cumulative_returns
            WHERE asset_id = ?
            ORDER BY RANDOM()
            LIMIT ?
            """,
            (asset_id, n),
        )
        rows = cur.fetchall()
    return [{"date": d, "return": v} for d, v in rows]