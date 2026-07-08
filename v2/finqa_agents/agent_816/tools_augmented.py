import sqlite3
from typing import List, Tuple, Optional

# -----------------------------------------------------------------------------
#  Augmented Tool Set for the Synthetic Finance Environment
# -----------------------------------------------------------------------------
#  All tools rely on the SQLite database produced by
#  `synthetic_db_generator_augmented.py`.  The goal of this module is to expose
#  *business-friendly* helper functions that an autonomous agent can compose to
#  reach the final answer (percentage change in the valuation-allowance between
#  2012 and 2013 for the company’s primary segment).
# -----------------------------------------------------------------------------

DB_PATH: str = "synthetic_finance.db"  # Default path used by the generators

# -----------------------------------------------------------------------------
#                       LOW-LEVEL DATABASE HELPERS
# -----------------------------------------------------------------------------

def _fetch_one(sql: str, params: Tuple) -> Optional[Tuple]:
    """Internal helper that executes a SELECT and fetches a single row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper that executes a SELECT and fetches all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
#                               CORE TOOLS
# -----------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return a list containing the business-segment identifiers present in the DB."""
    rows = _fetch_all(
        "SELECT DISTINCT segment FROM valuation_allowance_balance ORDER BY segment;",
        (),
    )
    return [r[0] for r in rows]


def get_primary_segment() -> str:
    """Return the company’s *primary* reporting segment.

    For the purposes of this synthetic data-set, the primary segment is the one
    labelled “consolidated”.  Having a dedicated tool avoids hard-coding the
    value elsewhere and inserts an additional hop in the reasoning chain.
    """
    return "consolidated"


def get_year_end_balance(segment: str, year: int) -> int:
    """Return the year-end valuation-allowance balance for `segment` and `year`."""
    row = _fetch_one(
        """
        SELECT balance
        FROM   valuation_allowance_balance
        WHERE  segment = ? AND year = ?;
        """,
        (segment, year),
    )
    if row is None:
        raise ValueError(f"No balance found for segment='{segment}', year={year}.")
    return int(row[0])


def get_allowance_movements_summary(segment: str, year: int) -> Tuple[int, int, int]:
    """Return (total_increases, total_decreases, net_change) for a given year.

    Although not strictly required for answering the target question, exposing
    movement data provides an alternative (and potentially distracting) path to
    reconstruct year-end balances.
    """
    rows = _fetch_all(
        """
        SELECT movement_type, amount
        FROM   allowance_movements
        WHERE  segment = ? AND year = ?;
        """,
        (segment, year),
    )
    inc, dec = 0, 0
    for typ, amt in rows:
        if typ == "increase":
            inc += amt
        else:  # decrease
            dec += amt
    net = inc - dec
    return inc, dec, net

# -----------------------------------------------------------------------------
#                           UTILITY / MATH TOOLS
# -----------------------------------------------------------------------------

def calculate_percentage_change(old_value: int, new_value: int, round_to: int = 2) -> str:
    """Return the percentage change from `old_value` → `new_value` formatted as str."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    pct = (new_value - old_value) / old_value * 100
    pct = round(pct, round_to)
    # Format with explicit sign for positive results.
    return f"{pct}%" if pct < 0 else f"+{pct}%"

# -----------------------------------------------------------------------------
#                           DISTRACTOR / NOISE TOOLS
# -----------------------------------------------------------------------------

def get_note_for_year(year: int) -> str:
    """Return one arbitrarily selected disclosure note for `year` (noise tool)."""
    row = _fetch_one(
        """
        SELECT note
        FROM   notes
        WHERE  year = ?
        ORDER BY RANDOM() LIMIT 1;
        """,
        (year,),
    )
    return row[0] if row else ""
