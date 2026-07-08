import sqlite3
from pathlib import Path
from typing import List, Dict, Optional
import json

"""
Augmented Tools Layer
=====================
These tools sit on top of the **augmented synthetic database** created by
`synthetic_db_generator_augmented.py`.  Each tool is an **atomic capability**
that an agent can call.  The correct solution path will typically require the
agent to chain several of these calls together.

Key Ideas for the Augmented Setting
----------------------------------
1.  Totals for a line-item can be obtained in *two* different ways:
    a. Reading the pre-aggregated figure from the `yearly_balance_sheet` table.
    b. Summing the (noisier) per-segment allocations from `segment_allocation`.

2.  The *cash-flow* impact of a working-capital change is **not** directly
    stored in the DB.  Instead a separate interpretative tool is provided that
    implements the accounting logic.

3.  Several helper / distractor tools expose information that is *not* required
    for the minimal plan, increasing the search space for an LLM agent.
"""

# -----------------------------------------------------------------------------
# Internal helpers – **NOT** exposed to the agent
# -----------------------------------------------------------------------------
_DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Optional[Path] = None):
    db_file = db_path or _DEFAULT_DB_PATH
    if not db_file.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {db_file.resolve()}. "
            "Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(db_file)


def _fetch_one(query: str, params: tuple):
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# -----------------------------------------------------------------------------
# Actual TOOLS – functions that will be registered with the agent
# -----------------------------------------------------------------------------

def list_available_line_items() -> List[str]:
    """Return a list of all line-item names present in the reference table."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM line_item_reference ORDER BY name ASC;")
    items = [r[0] for r in cur.fetchall()]
    conn.close()
    return items


def list_business_segments() -> List[str]:
    """Return the list of business segments (e.g. Americas, EMEA, Asia)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM business_segment ORDER BY name ASC;")
    segs = [r[0] for r in cur.fetchall()]
    conn.close()
    return segs


def get_line_item_total(line_item: str, year: int) -> int:
    """Get the *reported* total amount (in millions USD) for a line item in a given year.

    This reads from the `yearly_balance_sheet` table which already contains the
    consolidated figure (i.e. sum of all segments).
    """
    row = _fetch_one(
        """
        SELECT y.amount_mn
        FROM yearly_balance_sheet y
        JOIN line_item_reference l ON l.id = y.line_item_id
        WHERE l.name = ? AND y.year = ?
        """,
        (line_item, year),
    )
    if row is None:
        raise ValueError(f"No data for line item '{line_item}' in year {year}.")
    return int(row[0])


def get_segment_allocations(line_item: str, year: int) -> str:
    """Return the breakdown of a line-item across business segments as **JSON**.

    The result is a JSON string of the form:
        [
          {"segment": "Americas", "amount": 12345},
          {"segment": "EMEA",     "amount": 11000},
          {"segment": "Asia",     "amount": 9876}
        ]

    Agents can either parse & sum these values themselves **or** use the helper
    `sum_segment_allocations` to do so for them.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.name, a.amount_mn
        FROM segment_allocation a
        JOIN line_item_reference l ON l.id = a.line_item_id
        JOIN business_segment  s ON s.id = a.segment_id
        WHERE l.name = ? AND a.year = ?
        ORDER BY s.name
        """,
        (line_item, year),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        raise ValueError(f"No segment allocation data for '{line_item}' in {year}.")
    result = [{"segment": seg, "amount": int(amt)} for seg, amt in rows]
    return json.dumps(result)


def sum_segment_allocations(segment_allocations_json: str) -> int:
    """Given the JSON returned by `get_segment_allocations`, compute the total sum."""
    allocations = json.loads(segment_allocations_json)
    total = sum(item["amount"] for item in allocations)
    return int(total)


def calculate_year_over_year_change(line_item: str, base_year: int, comparison_year: int) -> int:
    """Return the change in a line-item between two years (comparison – base)."""
    amount_base = get_line_item_total(line_item, base_year)
    amount_comp = get_line_item_total(line_item, comparison_year)
    return int(amount_comp - amount_base)


def interpret_working_capital_change(line_item: str, change: int) -> int:
    """Convert a working-capital balance change into its cash-flow impact.

    Basic accounting logic applied here:
        • Receivables & Inventory:  CFO impact = –change
        • Payables & Accruals:     CFO impact = +change

    Only the first bullet is relevant for the current question, but the
    implementation is generic.
    """
    line_item_lc = line_item.strip().lower()
    if line_item_lc in {"receivables", "inventory"}:
        return -change
    elif line_item_lc in {"payables", "accounts payable", "accrued expenses"}:
        return change
    else:
        raise ValueError(
            "Unsupported line item for working-capital interpretation: " + line_item
        )
