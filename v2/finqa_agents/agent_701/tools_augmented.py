import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Create a SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# Public tools the agent can call
# ---------------------------------------------------------------------------

def list_event_types(db_path: str = DB_PATH) -> List[str]:
    """Return the list of all cash-flow event names available in the dataset.

    Example output: ["STOCK_OPT_EX", "DIVIDEND", "SHARE_REPURCHASE", ...]
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM event_codes ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def list_quarters_for_year(year: int, db_path: str = DB_PATH) -> List[int]:
    """Return a sorted list of quarter numbers (1-4) that exist for *year*."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT quarter FROM quarters WHERE year = ? ORDER BY quarter", (year,))
    quarters = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return quarters


def get_quarterly_cash_for_event(year: int, quarter: int, event_name: str, *,
                                 currency: str = "USD", db_path: str = DB_PATH) -> Optional[float]:
    """Return the cash amount (in *currency*, millions) for *event_name* in the
    specified fiscal *year* and *quarter*.

    If the record does not exist, returns ``None``.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ct.amount_million
        FROM cash_transactions AS ct
          JOIN quarters        AS q  ON q.id  = ct.quarter_id
          JOIN event_codes     AS ec ON ec.id = ct.event_code_id
        WHERE q.year = ? AND q.quarter = ? AND ec.name = ? AND ct.currency = ?
        """,
        (year, quarter, event_name, currency),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


def compute_sum(values: List[float]) -> float:
    """Return the arithmetic sum of *values* (helper abstraction)."""
    return float(sum(values))


def compute_ratio(numerator: float, denominator: float, *, decimals: int = 2) -> str:
    """Compute *numerator / denominator* rounded to *decimals* places. Returned
    as a formatted string so the agent can directly report it.
    """
    if denominator == 0:
        raise ValueError("Denominator is zero; cannot compute ratio.")
    ratio = numerator / denominator
    rounded = round(ratio + 1e-9, decimals)  # tiny epsilon for stable rounding
    fmt = f"{{:.{decimals}f}}"
    return fmt.format(rounded)
