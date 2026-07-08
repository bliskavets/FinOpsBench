import sqlite3
from typing import List, Optional, Dict

"""
A richer toolkit built on top of the *augmented* synthetic database
(schema defined in `synthetic_db_generator_augmented.py`).

The helper functions below purposefully split the navigation path into
several hops so that an agent needs to reason through multiple tool
calls to obtain the final answer.  Direct "give-me-the-variance" style
helpers are intentionally **not** provided.
"""

DB_PATH = "synthetic_finance.db"  # all tools talk to the same file


# ---------------------------------------------------------------------------
#  Internal helper – open read-only connection so tools cannot damage data
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a read-only sqlite3 connection object."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  TOOL 1 – Map ticker symbol to internal company-id
# ---------------------------------------------------------------------------

def get_company_id_by_ticker(ticker: str) -> Optional[int]:
    """Return the *companies.id* that corresponds to the given ticker symbol.

    Example::
        >>> get_company_id_by_ticker("CE")
        1

    Returns `None` if the ticker is unknown.
    """
    ticker = ticker.upper().strip()
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE ticker = ?", (ticker,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  TOOL 2 – List quarter IDs for a company filtered by year / month keywords
# ---------------------------------------------------------------------------

def find_quarter_ids_for_company(
    company_id: int,
    *,
    month_keyword: Optional[str] = None,
    year: Optional[int] = None,
) -> List[int]:
    """Return a list of *quarters.id* for a specific company.

    Optional filters:
        month_keyword – a case-insensitive substring that must appear in
                         *quarters.label* (e.g. "September").
        year          – numeric year that must appear in the label.

    This design forces an agent to chain several calls: first obtain the
    company id, then discover candidate quarters, then examine prices.
    """

    clauses = ["company_id = :cid"]
    params = {"cid": company_id}

    if month_keyword is not None:
        clauses.append("lower(label) LIKE :month")
        params["month"] = f"%{month_keyword.lower()}%"
    if year is not None:
        clauses.append("label LIKE :year")
        params["year"] = f"%{year}%"

    where_sql = " AND ".join(clauses)

    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM quarters WHERE {where_sql}", params)
    rows = cur.fetchall()
    conn.close()

    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
#  TOOL 3 – Fetch a *single* price value given quarter+type
# ---------------------------------------------------------------------------

def get_price_value(quarter_id: int, price_type: str) -> Optional[float]:
    """Return the numeric price for the designated *price_type*.

    Valid *price_type* values include "high", "low", "open", "close".
    Returns `None` if the (quarter_id, price_type) combination does not
    exist.
    """
    price_type = price_type.lower().strip()
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT price_value FROM prices
        WHERE quarter_id = :qid AND lower(price_type) = :ptype
        """,
        {"qid": quarter_id, "ptype": price_type},
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  TOOL 4 (auxiliary / distractor) – Average of OPEN & CLOSE for a quarter
# ---------------------------------------------------------------------------

def get_average_open_close(quarter_id: int) -> Optional[float]:
    """Compute the average of the OPEN and CLOSE prices for a quarter.

    This tool is **not** required to solve the target question but may
    look tempting to an agent.  It exists to increase the search space.
    """
    open_p = get_price_value(quarter_id, "open")
    close_p = get_price_value(quarter_id, "close")
    if open_p is None or close_p is None:
        return None
    return round((open_p + close_p) / 2, 4)


# ---------------------------------------------------------------------------
#  TOOL 5 (auxiliary / distractor) – Retrieve the textual quarter label
# ---------------------------------------------------------------------------

def get_quarter_label(quarter_id: int) -> Optional[str]:
    """Return the human-readable label stored in *quarters.label*."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT label FROM quarters WHERE id = ?", (quarter_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
