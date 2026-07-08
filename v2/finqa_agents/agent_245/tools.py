import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a fresh read-only connection to the SQLite database."""
    # Opening in URI mode with immutable=1 gives a read-only connection when possible.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tool functions (these will be exposed to the agent).
# Each function is deliberately kept narrowly-scoped so that the agent must
# combine several of them in order to reach the answer (multi-hop reasoning).
# ---------------------------------------------------------------------------

def list_purchase_period_ids_for_year(year: int) -> List[int]:
    """Return a list of period IDs that fall within the given calendar year.

    Example
    -------
    >>> list_purchase_period_ids_for_year(2006)
    [1, 2, 3]
    """
    sql = """
        SELECT id
        FROM purchase_periods
        WHERE strftime('%Y', period_start) = ?
        ORDER BY period_start;
    """
    with _get_conn() as conn:
        rows = conn.execute(sql, (str(year),)).fetchall()
    return [row[0] for row in rows]


def get_period_start_date(period_id: int) -> str:
    """Return the period_start date (ISO format: YYYY-MM-DD) for the period id."""
    sql = "SELECT period_start FROM purchase_periods WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (period_id,)).fetchone()
    if row is None:
        raise ValueError(f"No period with id {period_id}")
    return row[0]


def get_public_program_shares_for_period(period_id: int) -> int:
    """Return the number of shares purchased under publicly announced programs for a period."""
    sql = "SELECT shares_purchased_public_programs FROM purchase_periods WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (period_id,)).fetchone()
    if row is None:
        raise ValueError(f"No period with id {period_id}")
    return row[0]