"""tools.py

A minimal collection of helper tools that an agent can use to answer
questions about Humana's dividend declared on 2016-10-26 and the
corresponding stockholders of record on 2017-01-12.

Each tool is deliberately narrow in scope so that answering the final
question requires **multiple** invocations / reasoning steps.

All tools hide the underlying SQL and provide a clean, human-readable
interface.  The database file used defaults to ``synthetic_finance.db``
but can be overridden through the environment variable
``FINANCE_DB_PATH``.
"""

import os
import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_db_connection():
    """Return a *read-only* sqlite3 connection to the synthetic database."""
    db_path = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")
    # Using URI with immutable=1 (read-only) to be safe.  Older SQLite
    # versions silently ignore it, which is fine for our purposes.
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Make sure the generator script has been executed."
        )
    return sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_dividend_per_share(record_date: str) -> Optional[float]:
    """Return **dividend per share (USD)** for the given *record date*.

    Parameters
    ----------
    record_date : str
        Date in ISO-8601 format (YYYY-MM-DD) corresponding to the
        *stockholders of record* date.

    Returns
    -------
    float | None
        Dividend per share in US dollars, or ``None`` if no matching
        record exists.
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT per_share FROM dividends WHERE record_date = ?
            """,
            (record_date,),
        )
        row = cur.fetchone()
        return row[0] if row else None

def get_dividend_aggregate_amount_million(record_date: str) -> Optional[float]:
    """Return **aggregate dividend amount (USD, in millions)** for the given *record date*.

    Parameters
    ----------
    record_date : str
        ISO-8601 stockholders of record date.

    Returns
    -------
    float | None
        Aggregate amount in *millions* of US dollars, or ``None`` if not
        found.
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT aggregate_million FROM dividends WHERE record_date = ?
            """,
            (record_date,),
        )
        row = cur.fetchone()
        return row[0] if row else None

def calculate_number_of_stockholders(per_share_usd: float, aggregate_million_usd: float) -> int:
    """Calculate and **round** the number of shares (in millions) entitled to the dividend.

    The computation is straightforward:

    shares = (aggregate_million × 1_000_000) / per_share
    shares_in_millions = shares / 1_000_000

    The result is rounded to the nearest whole million because companies
    typically disclose share counts in millions.
    """
    if per_share_usd <= 0:
        raise ValueError("Per-share dividend must be positive.")
    total_usd = aggregate_million_usd * 1_000_000
    shares = total_usd / per_share_usd
    shares_million = shares / 1_000_000
    return int(round(shares_million))
