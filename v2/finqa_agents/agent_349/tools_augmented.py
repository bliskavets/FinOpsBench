import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

"""
A richer set of abstractions on top of the *augmented* synthetic_finance.db.
These helpers are the only interface an agent will have to the underlying
SQLite database; direct SQL access is **not** exposed.

The design purposefully separates information so that an agent must combine
outputs from multiple tools ("multi-hop" reasoning) to reach the answer.
For example, a blended statutory tax rate is **not** available in a single
call – the agent has to fetch the federal and state portions separately and
add them.  Likewise, OCI rows expose *only* before-tax amounts, obliging the
agent to apply the tax rate itself using `calculate_net_after_tax()`.

Tools fall into three broad buckets:
  1. OCI-related queries
  2. Tax-rate queries
  3. Generic helper / distraction utilities
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

def _open_connection():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# 1) OCI-RELATED TOOLS
# ---------------------------------------------------------------------------

def list_oci_items_before_tax(year: int, *, only_equity_affecting: Optional[bool] = None) -> List[Dict]:
    """Return OCI line-items for *year* exposing **before-tax** figures only.

    Parameters
    ----------
    year : int
        Year of interest.
    only_equity_affecting : bool | None, optional
        • True  – return rows where remains_in_equity == 1
        • False – return rows where remains_in_equity == 0
        • None  – return *all* rows (default)

    Returned dictionaries have keys:
        description          – textual description of the component
        amount_before_tax    – int, expressed in millions
        remains_in_equity    – 1 or 0
        entry_type           – e.g. "adjustment", "reclassification"
    """

    conn = _open_connection()
    cur = conn.cursor()

    sql = (
        """
        SELECT c.description, li.amount_before_tax, li.remains_in_equity, li.entry_type
          FROM oci_line_items        AS li
          JOIN oci_components        AS c  ON c.component_id = li.component_id
         WHERE li.year = ?
        """
    )
    params = [year]

    if only_equity_affecting is True:
        sql += " AND li.remains_in_equity = 1"
    elif only_equity_affecting is False:
        sql += " AND li.remains_in_equity = 0"

    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "description": r[0],
            "amount_before_tax": r[1],
            "remains_in_equity": r[2],
            "entry_type": r[3],
        }
        for r in rows
    ]


def get_oci_item_for_component(year: int, component_description: str) -> Dict:
    """Fetch a *single* OCI line-item for the given year + component description.

    Raises
    ------
    ValueError if the component / year combination is not found.
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT li.amount_before_tax, li.remains_in_equity, li.entry_type
          FROM oci_line_items AS li
          JOIN oci_components AS c ON c.component_id = li.component_id
         WHERE li.year = ? AND LOWER(c.description) = LOWER(?)
        """,
        (year, component_description.strip().lower()),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"OCI component '{component_description}' for {year} not found.")

    return {
        "amount_before_tax": row[0],
        "remains_in_equity": row[1],
        "entry_type": row[2],
    }

# ---------------------------------------------------------------------------
# 2) TAX-RATE TOOLS
# ---------------------------------------------------------------------------

def get_federal_tax_rate(year: int) -> float:
    """Return the federal statutory tax rate for *year* (decimal form)."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT rate FROM federal_tax_rates WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Federal tax rate for {year} not found in database.")
    return float(row[0])


def get_state_tax_rate(year: int) -> float:
    """Return the state statutory tax rate for *year* (decimal form)."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT rate FROM state_tax_rates WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"State tax rate for {year} not found in database.")
    return float(row[0])


def calculate_net_after_tax(before_tax_amount: int, federal_rate: float, state_rate: float) -> int:
    """Convert *before_tax_amount* (millions) to net-of-tax using separate rates.

    The synthetic environment assumes that the *blended* statutory rate is the
    **simple sum** of the federal and state portions.  The result is rounded to
    the nearest whole million to stay consistent with integer-scale data.
    """
    blended_rate = federal_rate + state_rate
    net_amount = round(before_tax_amount * (1 - blended_rate))
    return int(net_amount)

# ---------------------------------------------------------------------------
# 3) GENERIC / DISTRACTION TOOLS (not needed for the correct plan)
# ---------------------------------------------------------------------------

def list_available_oci_years() -> List[int]:
    """Return all years for which OCI data exists (useful but also a distraction)."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM oci_line_items ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_disclosure_footnote(footnote_id: int) -> str:
    """Return the text of a (mostly irrelevant) disclosure footnote."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT note FROM disclosure_footnotes WHERE id = ?;", (footnote_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Footnote id {footnote_id} not found.")
    return row[0]
