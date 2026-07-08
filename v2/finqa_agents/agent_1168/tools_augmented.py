"""tools_augmented.py
High-level, human-readable helper functions that expose *only* the task-relevant
information contained in the **augmented** synthetic finance database created
by `synthetic_db_generator_augmented.py`.

The tools are purposely designed so that answering the question requires
multiple hops:

1.   Identify the company (ticker ➜ company_id).
2.   Identify the repurchase programme(s) that were *active* during the target
     quarter.
3.   Fetch the monthly repurchase statistics for those programmes and months.
4.   Convert the (shares, average-price) pairs into *cash outflow* estimates and
     aggregate them.

Additional "noise" helpers (e.g. `get_daily_transactions`) are exposed to lure
less robust agents into unnecessary reasoning paths; they are **not** needed
for the optimal solution.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import List, Tuple

###############################################################################
#                              Internal helpers                               #
###############################################################################
_DB_PATH = Path("synthetic_finance.db")


def _connect():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Make sure you have run "
            "synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(_DB_PATH)


def _iso_to_date(s: str) -> date:  # "YYYY-MM-DD" ➜ datetime.date
    y, m, d = map(int, s.split("-"))
    return date(y, m, d)


###############################################################################
#                               Public tools                                  #
###############################################################################

def list_companies() -> List[Tuple[int, str, str]]:
    """Return `(company_id, ticker, name)` for **all** companies."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT company_id, ticker, name FROM companies ORDER BY company_id")
    rows = cur.fetchall()
    conn.close()
    return [(int(cid), tic, nm) for cid, tic, nm in rows]


def get_company_by_ticker(ticker: str) -> Tuple[int, str]:
    """Return `(company_id, name)` for the given *ticker* (case-insensitive)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT company_id, name FROM companies
        WHERE LOWER(ticker) = LOWER(?)
        """,
        (ticker,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Ticker '{ticker}' not found in companies table.")
    return int(row[0]), row[1]


def get_programs_for_company_in_period(
    company_id: int, *, period_start: str, period_end: str
) -> List[int]:
    """Return all repurchase programme IDs *active* at any point in the period.

    A programme is deemed *active* if its date window overlaps the given
    `[period_start, period_end]` range (inclusive).

    Parameters
    ----------
    company_id : int
        From `get_company_by_ticker()`.
    period_start, period_end : str
        ISO date strings "YYYY-MM-DD" that delimit the period of interest.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT program_id, start_date, end_date
        FROM repurchase_programs
        WHERE company_id = ?
        """,
        (company_id,),
    )
    start_d = _iso_to_date(period_start)
    end_d = _iso_to_date(period_end)
    active: List[int] = []
    for pid, p_start, p_end in cur.fetchall():
        p_start_d = _iso_to_date(p_start)
        p_end_d = _iso_to_date(p_end)
        # Overlap test: (A ≤ D) ∧ (C ≤ B) for ranges [A,B] & [C,D]
        if p_start_d <= end_d and start_d <= p_end_d:
            active.append(int(pid))
    conn.close()
    return sorted(active)


def quarter_months(year: int, quarter: int) -> List[str]:
    """Return the 3 month strings ("YYYY-MM") that belong to a given quarter."""
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("quarter must be 1, 2, 3, or 4")
    first_month = 1 + 3 * (quarter - 1)
    return [f"{year}-{m:02d}" for m in range(first_month, first_month + 3)]


def get_monthly_stat(program_id: int, month: str) -> Tuple[float, float]:
    """Return `(shares_thousands, average_price)` for a programme in *month*.

    If no data exist, a `ValueError` is raised.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT shares_thousands, average_price
        FROM monthly_repurchase_stats
        WHERE program_id = ? AND month = ?
        """,
        (program_id, month),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No monthly statistics for programme {program_id!r} in month '{month}'."
        )
    return float(row[0]), float(row[1])


def calculate_amount_spent(shares_thousands: float, average_price: float) -> float:
    """Compute *dollar* amount (in thousands) spent: **shares × price**.

    Returned value keeps full floating-point precision; rounding, if any, is
    left to the caller.
    """
    return shares_thousands * average_price

###############################################################################
#                        Optional "distractor" utilities                      #
###############################################################################

def get_daily_transactions(
    program_id: int, *, start_date: str | None = None, end_date: str | None = None
) -> List[Tuple[str, int, float]]:
    """Return `(trade_date, shares, price)` for individual trades.

    This *granular* view is **not** required for the canonical solution but is
    exposed to increase the search space for naïve agents.
    """
    conn = _connect()
    cur = conn.cursor()

    query = "SELECT trade_date, shares, price FROM daily_repurchase_transactions WHERE program_id = ?"
    params: list = [program_id]

    if start_date is not None:
        query += " AND trade_date >= ?"
        params.append(start_date)
    if end_date is not None:
        query += " AND trade_date <= ?"
        params.append(end_date)

    query += " ORDER BY trade_date"

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [(td, int(sh), float(pr)) for td, sh, pr in rows]
