import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""
A richer set of tools that operate on the *augmented* version of
synthetic_finance.db produced by synthetic_db_generator_augmented.py.
The tools are intentionally more granular than the minimal set that would
solve the task so that the agent has to compose several calls and also sort
through some irrelevant information.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _connect_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run the DB generator first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# 1. list_acquisitions_on_date
# ---------------------------------------------------------------------------

def list_acquisitions_on_date(date_iso: str) -> List[Dict[str, Any]]:
    """Return all acquisitions that have the exact acquisition_date provided.

    Output example:
        [
            {
                "id": 1,
                "company_name": "ICOS",
                "total_purchase_price": 2320.7
            },
            { ... },
        ]
    """
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, company_name, total_purchase_price
        FROM acquisitions
        WHERE acquisition_date = ?
        ORDER BY id;
        """,
        (date_iso,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "company_name": r[1],
            "total_purchase_price": r[2],
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# 2. list_asset_categories
# ---------------------------------------------------------------------------

def list_asset_categories() -> List[str]:
    """Return the full list of asset category names available in the DB."""
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute("SELECT category_name FROM asset_categories ORDER BY category_name;")
    cats = [r[0] for r in cur.fetchall()]
    conn.close()
    return cats

# ---------------------------------------------------------------------------
# 3. get_assets_by_category
# ---------------------------------------------------------------------------

def get_assets_by_category(acquisition_id: int, category_name: str) -> List[Dict[str, Any]]:
    """Return all asset rows (name & amount) that belong to *category_name* for
    the given acquisition.  If the category does not exist, an empty list is
    returned.

    Output example:
        [
            {"asset_name": "goodwill", "amount": 646.7}
        ]
    """
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM asset_categories WHERE LOWER(category_name)=LOWER(?)", (category_name,)
    )
    row = cur.fetchone()
    if row is None:
        conn.close()
        return []
    category_id = row[0]
    cur.execute(
        """
        SELECT asset_name, amount
        FROM acquisition_assets
        WHERE acquisition_id = ? AND category_id = ?
        """,
        (acquisition_id, category_id),
    )
    out = [{"asset_name": r[0], "amount": r[1]} for r in cur.fetchall()]
    conn.close()
    return out

# ---------------------------------------------------------------------------
# 4. list_liabilities  (noise – seldom useful for this question)
# ---------------------------------------------------------------------------

def list_liabilities(acquisition_id: int) -> List[Dict[str, Any]]:
    """Return all liability rows associated with an acquisition (mostly noise)."""
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT liability_name, amount
        FROM acquisition_liabilities
        WHERE acquisition_id = ?
        """,
        (acquisition_id,),
    )
    out = [{"liability_name": r[0], "amount": r[1]} for r in cur.fetchall()]
    conn.close()
    return out

# ---------------------------------------------------------------------------
# 5. get_fx_rates (completely irrelevant but tempting trap)
# ---------------------------------------------------------------------------

def get_fx_rates(date_iso: str) -> List[Dict[str, Any]]:
    """Return FX rates stored for a particular date (noise/trap)."""
    conn = _connect_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT currency, rate FROM fx_rates WHERE date = ? ORDER BY currency;", (date_iso,)
    )
    out = [{"currency": r[0], "rate": r[1]} for r in cur.fetchall()]
    conn.close()
    return out

# ---------------------------------------------------------------------------
# 6. math helpers – sum_amounts & compute_percentage
# ---------------------------------------------------------------------------

def sum_amounts(records: List[Dict[str, Any]], value_key: str = "amount") -> float:
    """Sum numeric *value_key* across a list of dicts. Rounds to 4 decimals."""
    return round(sum(rec.get(value_key, 0.0) for rec in records), 4)


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Return (numerator / denominator) * 100 rounded to `decimals` decimal places."""
    if denominator == 0:
        raise ValueError("Denominator must not be zero when computing percentage")
    return round(numerator / denominator * 100, decimals)
