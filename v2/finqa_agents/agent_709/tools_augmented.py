import sqlite3
from typing import List, Tuple, Optional

"""
Augmented tool-set that exposes a curated, higher-level interface to the
synthetic_finance.db produced by synthetic_db_generator_augmented.py.

The goal is to oblige an agent to perform multiple hops in order to derive
answers while simultaneously adding some distracting capabilities that are
irrelevant for the target question.
"""

DB_PATH = "synthetic_finance.db"  # expected default path – can be overridden by env var if needed

###############################################################################
# Internal helpers                                                            #
###############################################################################


def _connect():
    return sqlite3.connect(DB_PATH)


def _fetch_val(query: str, params: Tuple) -> Optional[int]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


###############################################################################
# Tools that might actually be useful                                         #
###############################################################################

def list_cash_categories() -> List[Tuple[str, str]]:
    """Return a list of all (code, description) pairs for restricted-cash categories."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT code, description FROM cash_category ORDER BY code")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_category_code_by_description(keyword: str) -> Optional[str]:
    """Fetch the *code* for the first category whose description contains *keyword* (case-insensitive)."""
    kw = f"%{keyword.lower()}%"
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT code
        FROM cash_category
        WHERE lower(description) LIKE ?
        """,
        (kw,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_restricted_cash_amount(date_iso: str, category_code: str) -> int:
    """Return the dollar *amount* of restricted cash for *category_code* on the given date."""
    val = _fetch_val(
        """
        SELECT rcd.amount
        FROM restricted_cash_detail rcd
        JOIN dim_date d     ON d.date_id = rcd.date_id
        JOIN cash_category c ON c.category_id = rcd.category_id
        WHERE d.iso_date = ? AND c.code = ?
        """,
        (date_iso, category_code),
    )
    if val is None:
        raise ValueError(f"No restricted-cash amount found for date={date_iso} & category={category_code}")
    return val


def get_total_restricted_cash(date_iso: str) -> int:
    """Return the total restricted cash amount for the supplied date (dollars)."""
    val = _fetch_val(
        """
        SELECT total_amt
        FROM restricted_cash_total t
        JOIN dim_date d ON d.date_id = t.date_id
        WHERE d.iso_date = ?
        """,
        (date_iso,),
    )
    if val is None:
        raise ValueError(f"No total restricted-cash entry for date {date_iso}")
    return val


def calculate_percentage(part: int, whole: int, rounding: str = "round") -> str:
    """Return human-readable integer percent string like "81%" given numerator & denominator."""
    if whole == 0:
        raise ValueError("Denominator 'whole' cannot be zero.")
    pct_val = part / whole * 100
    if rounding == "floor":
        pct = int(pct_val // 1)
    elif rounding == "ceil":
        pct = int(-(-pct_val // 1))  # ceiling
    else:
        pct = int(round(pct_val))
    return f"{pct}%"

###############################################################################
# Distractor / decoy tools                                                    #
###############################################################################

def get_hedge_swap_overview(limit: int = 3) -> List[Tuple[int, str, int, float, str]]:
    """Return a *snapshot* of random hedge-swap rows (swap_id, start_date, notional, fair_value, status).
    Completely unrelated to restricted-cash calculations, provided as a potential distraction.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """SELECT swap_id, start_date, notional, fair_value, status
           FROM hedge_swaps
           ORDER BY RANDOM()
           LIMIT ?""",
        (limit,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows
