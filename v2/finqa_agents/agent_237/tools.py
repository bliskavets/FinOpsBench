import sqlite3
from typing import List
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Return a new sqlite connection to the synthetic finance DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Valuation‐allowance helper tools (only what is necessary for the question)
# ---------------------------------------------------------------------------

def list_valuation_allowance_periods() -> List[str]:
    """Return a list of all period labels present in the valuation_allowance_balances table.

    Example return value:
        ["balance at may 31 2014", "balance at may 31 2015", ...]
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT period FROM valuation_allowance_balances ORDER BY id;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_period_id(period_label: str) -> int:
    """Given a period label string, return its primary-key id in the table.

    Raises
    ------
    ValueError
        If the period is not found in the table.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM valuation_allowance_balances WHERE period = ?;",
            (period_label,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Period label '{period_label}' not found in DB")
    return row[0]


def get_valuation_allowance_balance_by_id(period_id: int) -> int:
    """Return the valuation-allowance balance (in thousands) for the given row id."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM valuation_allowance_balances WHERE id = ?;",
            (period_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Period id {period_id} not found in DB")
    return row[0]


__all__ = [
    "list_valuation_allowance_periods",
    "get_period_id",
    "get_valuation_allowance_balance_by_id",
]