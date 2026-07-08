import sqlite3
from pathlib import Path
from typing import List, Union

_DB_PATH = Path("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# -----------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the synthetic database.

    Each tool opens its own connection so that the environment remains
    completely stateless between calls (important for certain orchestration
    frameworks).  The DB file is expected to be created beforehand by
    synthetic_db_generator.py.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at '{_DB_PATH.resolve()}'. Make sure "
            "to run synthetic_db_generator.py before calling the tools."
        )

    # SQLite URI with immutable=1 opens the DB in read-only mode which is a
    # safer default for tools.
    uri = f"file:{_DB_PATH.as_posix()}?immutable=1"
    return sqlite3.connect(uri, uri=True)


def _fetch_one(query: str, params: tuple) -> Union[tuple, None]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# -----------------------------------------------------------------------------
# PUBLIC TOOLS – these will be visible to the agent.
# -----------------------------------------------------------------------------

def list_repurchase_period_ids() -> List[int]:
    """Return the list of all repurchase period identifiers available.

    Example:
        >>> list_repurchase_period_ids()
        [1, 2, 3]
    """
    rows = _fetch_all("SELECT id FROM repurchase_periods ORDER BY id ASC", ())
    return [row[0] for row in rows]


def get_period_label(period_id: int) -> str:
    """Return the human-readable label of a repurchase period.

    Args:
        period_id: Identifier of the repurchase period (see
                    list_repurchase_period_ids).
    """
    row = _fetch_one(
        "SELECT period_label FROM repurchase_periods WHERE id = ?", (period_id,)
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


def get_total_shares_purchased(period_id: int) -> int:
    """Return the *total* number of shares purchased in a period (integer)."""
    row = _fetch_one(
        "SELECT shares_purchased_total FROM repurchase_periods WHERE id = ?",
        (period_id,),
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


def get_avg_price_paid(period_id: int) -> float:
    """Return the weighted average price paid per share in USD for a period."""
    row = _fetch_one(
        "SELECT avg_price_paid FROM repurchase_periods WHERE id = ?",
        (period_id,),
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


def get_remaining_authorisation_millions(period_id: int) -> float:
    """Return the remaining dollar value of the repurchase authorisation (millions USD) after the period."""
    row = _fetch_one(
        "SELECT remaining_auth_millions FROM repurchase_periods WHERE id = ?",
        (period_id,),
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]

# The list of functions to register with an agentic framework, if required.
__all__ = [
    "list_repurchase_period_ids",
    "get_period_label",
    "get_total_shares_purchased",
    "get_avg_price_paid",
    "get_remaining_authorisation_millions",
]