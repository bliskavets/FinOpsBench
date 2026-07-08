"""tools_augmented.py

An **augmented** collection of tools that provide *granular* access to the
synthetic_finance.db database created by `synthetic_db_generator_augmented.py`.
Each tool does **one small thing** – forcing an agent to chain several calls in
order to compute the desired growth-rate.

Schema recap (main, relevant tables)
-----------------------------------
securities(id, ticker, share_class, name)
reporting_periods(id, security_id, year, quarter, period_end)
quarterly_high_low(id, period_id, metric, price)
daily_prices(id, security_id, trade_date, close)

For safety, all connections are opened in *read-only* mode.
"""

from pathlib import Path
from typing import List, Optional, Tuple, Dict
import sqlite3

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _ro_conn() -> sqlite3.Connection:
    """Return a read-only sqlite3 connection."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    # `uri=True` is required when using the URI syntax.
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – every function below is meant to be callable by the agent
# ---------------------------------------------------------------------------

def list_securities() -> List[Tuple[int, str, str, str]]:
    """Return *all* securities in the database.

    Returns
    -------
    list of tuples
        (id, ticker, share_class, name)
    """
    with _ro_conn() as con:
        cur = con.execute(
            "SELECT id, ticker, share_class, name FROM securities ORDER BY id;"
        )
        return cur.fetchall()


def find_security_id(
    *, ticker: Optional[str] = None, share_class: Optional[str] = None
) -> Optional[int]:
    """Find a security_id given either its *ticker* or its *share class*.

    Exactly one of the parameters must be provided.  If both are provided the
    *ticker* takes precedence.  Returns `None` when no match is found.
    """
    if ticker is None and share_class is None:
        raise ValueError("Must provide at least `ticker` or `share_class`.")

    query = "SELECT id FROM securities WHERE "
    params = []
    if ticker is not None:
        query += "ticker = ?"
        params.append(ticker.upper())
    else:
        query += "UPPER(share_class) = ?"
        params.append(share_class.upper())

    query += " LIMIT 1;"

    with _ro_conn() as con:
        cur = con.execute(query, params)
        row = cur.fetchone()
    return None if row is None else int(row[0])


def get_reporting_period_id(
    security_id: int, *, year: int, quarter: str
) -> Optional[int]:
    """Return the *reporting_periods.id* for a given security / year / quarter."""
    with _ro_conn() as con:
        cur = con.execute(
            """
            SELECT id FROM reporting_periods
            WHERE security_id = ?
              AND year = ?
              AND UPPER(quarter) = UPPER(?)
            LIMIT 1;
            """,
            (security_id, year, quarter),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])


def get_quarter_metric(
    period_id: int, metric: str = "high"
) -> Optional[float]:
    """Fetch a *metric* ("high" or "low") price for a given period_id."""
    metric = metric.lower()
    if metric not in {"high", "low"}:
        raise ValueError("metric must be either 'high' or 'low'")

    with _ro_conn() as con:
        cur = con.execute(
            """
            SELECT price FROM quarterly_high_low
            WHERE period_id = ? AND metric = ?
            LIMIT 1;
            """,
            (period_id, metric),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_daily_close(security_id: int, trade_date: str) -> Optional[float]:
    """Return the closing price for *security_id* on a specific trade_date."""
    with _ro_conn() as con:
        cur = con.execute(
            """
            SELECT close FROM daily_prices
            WHERE security_id = ? AND trade_date = ?
            LIMIT 1;
            """,
            (security_id, trade_date),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def compute_percentage_change(
    start_price: float, end_price: float, *, dec_places: int = 1
) -> str:
    """Return the percentage change from *start_price* → *end_price* as a string.

    Example: compute_percentage_change(50, 40) -> "-20.0%"
    """
    if start_price == 0:
        raise ValueError("start_price cannot be zero")
    pct = ((end_price - start_price) / start_price) * 100.0
    pct = round(pct, dec_places)
    return f"{pct}%"