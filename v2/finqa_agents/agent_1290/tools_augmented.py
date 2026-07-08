"""Collection of high-level helper functions (tools) that expose the
necessary information contained in the *augmented* synthetic finance
SQLite database.  These are the only entry-points a reasoning agent is
allowed to invoke – it is **not** permitted to query the database
directly.

The functions purposefully return data in fairly granular form so that
solving the original task (percentage of debt maturing after 2011)
requires chaining several tool calls.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple

_DB_PATH = "synthetic_finance.db"  # updated by tests if needed


def _connect() -> sqlite3.Connection:  # pragma: no cover – trivial helper
    """Open a *read-only* SQLite connection to the synthetic database."""
    try:
        # URI mode guarantees read-only; falls back seamlessly where not supported
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Core domain tools (intentionally low-level to encourage tool chaining)
# ---------------------------------------------------------------------------

def list_all_instruments() -> List[Tuple[int, str, str]]:
    """Return a list of all financing instruments.

    Each element is a tuple *(id, name, type)*.  Example:
        [(1, "Senior Notes – Series A", "senior_note"), ...]
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id, name, type FROM instruments ORDER BY id;")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_maturity_amount_for_instrument(instrument_id: int, year_bucket: str) -> int:
    """Return the principal (in thousands USD) that the *given instrument*
    schedules to mature within *year_bucket* (e.g. "2007", "thereafter").

    If the instrument has no exposure in that bucket, returns **0** rather
    than raising.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
          FROM maturities
         WHERE instrument_id = ? AND year_bucket = ?;
        """,
        (instrument_id, year_bucket),
    )
    row = cur.fetchone()
    conn.close()
    return 0 if row is None else row[0]


def get_total_debt_maturities() -> int:
    """Return the aggregate amount (in thousands) of all scheduled maturities*.

    *This is the figure explicitly disclosed in the filing and stored in
    *aggregates.metric = "total_maturities"*.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM aggregates WHERE metric = 'total_maturities';"
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total maturities metric not present in database")
    return row[0]


# ---------------------------------------------------------------------------
# Supplementary / distractor helpers (may mislead a superficial strategy)
# ---------------------------------------------------------------------------

def list_year_buckets_for_instrument(instrument_id: int) -> List[str]:
    """Return all year buckets where the specified instrument has *any* balance."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT year_bucket FROM maturities WHERE instrument_id = ? ORDER BY year_bucket;",
        (instrument_id,),
    )
    buckets = [row[0] for row in cur.fetchall()]
    conn.close()
    return buckets


def get_total_distractor_debt() -> int:
    """Return an immaterial debt metric that is *not* needed to answer the task.

    This exists solely to provide an enticing but irrelevant data point.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM aggregates WHERE metric = 'total_distractor_debt';"
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return 0
    return row[0]
