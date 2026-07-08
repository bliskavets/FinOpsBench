"""tools_augmented.py

A richer set of high-level helper functions ("tools") for interacting with the
augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Only these abstractions may be used by an agent – *direct SQL queries are not
allowed*.

The tools are intentionally granular so that answering the question requires
several successive calls (multi-hop reasoning).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# Default location of the SQLite file created by the augmented generator
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a read-only query and return the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Exposed tool functions
# ---------------------------------------------------------------------------

def list_all_vesting_buckets() -> List[str]:
    """Return *all* vesting buckets that exist in the database in **alphabetical** order.

    Example return value: ["2017", "2018", ..., "thereafter"].
    """
    rows = _fetchall("SELECT bucket_name FROM vesting_bucket ORDER BY bucket_name ASC")
    return [r[0] for r in rows]


def get_bucket_numeric_year(bucket_name: str) -> int:
    """Return an integer that represents the chronological ordering of a bucket.

    If the bucket name is a four-digit year (e.g., "2020") it is converted to
    an int.  The special "thereafter" bucket (and any non-numeric bucket) maps
    to **9999**, which is later than any concrete year in the data set.
    """
    try:
        return int(bucket_name)
    except ValueError:
        # Non-numeric bucket ⇒ treat as far in the future
        return 9999


def get_shares_for_plan_and_bucket(plan: str, bucket_name: str) -> int:
    """Return the number of restricted shares scheduled to vest for *plan* in the
    specified *bucket*.

    Raises ValueError if the combination is not found.
    """
    row = _fetchone(
        """
        SELECT shares
        FROM   restricted_stock_vestings
        WHERE  plan = ? AND bucket_name = ?
        """,
        (plan, bucket_name),
    )
    if row is None:
        raise ValueError(f"No data for plan '{plan}' and bucket '{bucket_name}'.")
    return int(row[0])


def list_nonzero_buckets_for_plan(plan: str) -> List[str]:
    """Return a list of bucket names that have **non-zero** shares for the given plan."""
    rows = _fetchall(
        """
        SELECT bucket_name
        FROM   restricted_stock_vestings
        WHERE  plan = ? AND shares <> 0
        ORDER BY bucket_name ASC
        """,
        (plan,),
    )
    return [r[0] for r in rows]


# -----------------------  Optional / decoy helpers  ------------------------

def get_daily_close(symbol: str, trade_date: str) -> float:
    """Return the (irrelevant) closing price for *symbol* on *trade_date*.

    This tool exists purely as distraction; its data is not needed to solve the
    restricted-shares question.
    """
    row = _fetchone(
        """
        SELECT close
        FROM   daily_stock_price
        WHERE  symbol = ? AND trade_date = ?
        """,
        (symbol, trade_date),
    )
    if row is None:
        raise ValueError(f"Price for {symbol} on {trade_date} not found.")
    return float(row[0])
