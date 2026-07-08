import sqlite3
from pathlib import Path
from typing import List, Dict, Any

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper: internal connection creator (not exposed as a tool)
# ---------------------------------------------------------------------------

def _connect_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database was not found. Make sure to run the database generator first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tool 1: list_acquisitions_by_date
# ---------------------------------------------------------------------------

def list_acquisitions_by_date(date_iso: str) -> List[Dict[str, Any]]:
    """
    Return basic information about all acquisitions that happened on the
    specified date (ISO format YYYY-MM-DD).

    Output example (list of dicts):
        [
            {
                "id": 1,
                "company": "ICOS",
                "acquisition_date": "2007-01-29",
                "total_purchase_price": 2320.7
            }
        ]
    """
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, company, acquisition_date, total_purchase_price
        FROM acquisitions
        WHERE acquisition_date = ?
        """,
        (date_iso,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "company": r[1],
            "acquisition_date": r[2],
            "total_purchase_price": r[3],
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# Tool 2: get_all_line_items
# ---------------------------------------------------------------------------

def get_all_line_items(acquisition_id: int) -> List[Dict[str, Any]]:
    """
    Return all line-item valuations (name and value) that were assigned to the
    specified acquisition id.

    Output example:
        [
            {"item_name": "goodwill", "item_value": 646.7},
            {"item_name": "cash and short-term investments", "item_value": 197.7},
            ...
        ]
    """
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT item_name, item_value
        FROM acquisition_line_items
        WHERE acquisition_id = ?
        """,
        (acquisition_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"item_name": r[0], "item_value": r[1]} for r in rows]

# ---------------------------------------------------------------------------
# Tool 3: compute_percentage
# ---------------------------------------------------------------------------

def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """
    Compute (numerator / denominator) * 100 and round the result to the given
    number of decimal places (default 1). Returns a floating-point percent.
    """
    if denominator == 0:
        raise ValueError("denominator must not be zero when computing percentage")
    return round(numerator / denominator * 100, decimals)
