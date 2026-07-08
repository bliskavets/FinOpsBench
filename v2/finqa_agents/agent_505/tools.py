import sqlite3
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# A thin, human-friendly abstraction layer over the underlying SQLite
# database that stores the synthetic share-repurchase data.  Only the
# specific read-operations required to ultimately answer the target
# question are exposed.  There is deliberately no way for a caller to
# issue an arbitrary SQL query – the agent must reason about which of
# these higher-level tools to invoke and how to combine their outputs.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers (not exposed as tools)
# ─────────────────────────────────────────────────────────────────────────────

def _fetch_one(query: str, params: Tuple = ()):
    """Execute a query that must return a single row with a single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Tools exposed to the agent
# ─────────────────────────────────────────────────────────────────────────────

def list_share_repurchase_months() -> List[str]:
    """Return the list of months (labels) for which share-repurchase data is available, excluding the pre-computed 'total' row."""
    rows = _fetch_all(
        """
        SELECT month
        FROM share_repurchase
        WHERE lower(month) <> 'total'
        ORDER BY rowid  -- preserves original insertion order (Oct, Nov, Dec)
        """
    )
    return [r[0] for r in rows]


def get_shares_purchased(month: str) -> int:
    """Given a month label exactly as returned by list_share_repurchase_months(), return the number of shares purchased in that month."""
    return int(
        _fetch_one(
            "SELECT shares_purchased FROM share_repurchase WHERE month = ?", (month,)
        )
    )


def get_average_price(month: str) -> float:
    """Given a month label, return the average price paid per share (USD) for that month."""
    return float(
        _fetch_one(
            "SELECT average_price FROM share_repurchase WHERE month = ?", (month,)
        )
    )


def get_total_row() -> Dict[str, float]:
    """Return the data stored in the pre-computed 'total' row as a dict with keys 'shares' and 'average_price'.
    While an agent *could* compute the totals on its own via the monthly
    data, this convenience endpoint provides an alternative (potentially
    shorter) reasoning path.
    """
    row = _fetch_all("SELECT shares_purchased, average_price FROM share_repurchase WHERE lower(month) = 'total'")[0]
    return {"shares": int(row[0]), "average_price": float(row[1])}
