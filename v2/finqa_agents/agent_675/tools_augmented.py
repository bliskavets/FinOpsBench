import sqlite3
from datetime import datetime
from typing import Dict, Optional, Tuple, Any

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers ( NOT exposed to the agent – no docstring )
# ---------------------------------------------------------------------------

def _open_conn(path: str = DB_PATH):
    return sqlite3.connect(path)


def _row_to_dict(cur: sqlite3.Cursor, row: Tuple[Any, ...]) -> Dict[str, Any]:
    """Convert the *last executed* cursor description + the supplied row tuple
    into a dictionary that maps column names to values.  This is handy for
    small helper tools that want to return structured data.
    """
    return {desc[0]: value for desc, value in zip(cur.description, row)}

# ---------------------------------------------------------------------------
# Public tools – these WILL be advertised to the agent via introspection on
# the docstrings.  Keep them granular so the agent has to chain a few of them
# to reach the final answer.
# ---------------------------------------------------------------------------


def find_company_id_by_ticker(ticker: str) -> Optional[int]:
    """Look-up the internal **company_id** that corresponds to the provided stock
    ticker symbol (case-insensitive).  Returns the integer id or *None* if the
    ticker is not found.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT id FROM companies WHERE LOWER(ticker) = LOWER(?)", (ticker,))
        row = cur.fetchone()
        return int(row[0]) if row else None


def get_latest_dividend_id_before(company_id: int, date_iso: str) -> Optional[int]:
    """Return the **dividends.id** for the most recent dividend *announced* by the
    given company *on or before* the supplied ISO-8601 date.  If none exist,
    `None` is returned.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT id
            FROM dividends
            WHERE company_id = ?
              AND announcement_date <= ?
            ORDER BY announcement_date DESC, id DESC
            LIMIT 1
            """,
            (company_id, date_iso),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None


def get_dividend_per_share(dividend_id: int) -> float:
    """Given a **dividend_id**, fetch and return its `per_share_amount` as a float.
    Raises `ValueError` if the id cannot be found.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT per_share_amount FROM dividends WHERE id = ?", (dividend_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Dividend id {dividend_id} not found")
        return float(row[0])


def get_latest_holder_count_before(company_id: int, date_iso: str) -> Optional[int]:
    """Return the `holder_count` most recently disclosed *on or before* the given
    date for the specified company.  If there is no disclosure on or before the
    date, the function yields *None*.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT holder_count
            FROM holder_records
            WHERE company_id = ?
              AND reference_date <= ?
            ORDER BY reference_date DESC, id DESC
            LIMIT 1
            """,
            (company_id, date_iso),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None


def multiply(a: float, b: float) -> float:
    """Utility helper that simply returns *a × b* rounded to **two** decimals –
    useful so the agent can delegate arithmetic (some models struggle with
    exact floating-point multiplication).
    """
    return round(a * b, 2)

# ---------------------------------------------------------------------------
# Distraction / decoy tools (still perfectly functional but irrelevant)
# ---------------------------------------------------------------------------


def get_latest_close_price(company_id: int, date_iso: str) -> Optional[float]:
    """Return the stock's *closing* price for the **latest trading day on or before**
    the supplied date.  Provided as extra context but NOT required to solve the
    dividend question.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT close_price
              FROM price_history
             WHERE company_id = ?
               AND trade_date <= ?
             ORDER BY trade_date DESC
             LIMIT 1
            """,
            (company_id, date_iso),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_board_meeting_summaries(company_id: int) -> list:
    """Fetch textual summaries of all recorded board meetings for the selected
    company.   Pure noise for the task at hand.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT meeting_date, summary FROM board_meetings WHERE company_id = ? ORDER BY meeting_date;",
            (company_id,),
        )
        return [ _row_to_dict(cur, row) for row in cur.fetchall() ]
