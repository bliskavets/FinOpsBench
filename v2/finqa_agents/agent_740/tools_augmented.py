"""tools_augmented.py

Augmented tool-set built on top of the richer synthetic_finance.db that is
produced by `synthetic_db_generator_augmented.py`.

The tools intentionally expose the data in smaller, composable pieces in order
to force multi-step reasoning.  A couple of harmless but distracting tools are
also provided.
"""

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------

def _open_conn():
    return sqlite3.connect(DB_PATH)


def _get_segment_id(cur: sqlite3.Cursor, name: str) -> Optional[int]:
    cur.execute("SELECT segment_id FROM segments WHERE LOWER(name)=LOWER(?)", (name,))
    row = cur.fetchone()
    return None if row is None else int(row[0])


def _query_single_value(sql: str, params: tuple):
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_child_segments(parent_segment: str) -> List[str]:
    """
    Return the direct child segment names of the provided `parent_segment`.
    Example: list_child_segments("asia-pacific") → ["asia-pacific apparel", ...]
    """
    conn = _open_conn()
    cur = conn.cursor()
    parent_id = _get_segment_id(cur, parent_segment)
    if parent_id is None:
        conn.close()
        raise ValueError(f"Unknown segment '{parent_segment}'.")

    cur.execute("SELECT name FROM segments WHERE parent_id=?", (parent_id,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_operating_income_by_segment(segment: str, year: int, currency: str = "USD") -> float:
    """
    Retrieve the operating income (in THOUSANDS) for a given segment & year.
    If the stored currency differs from `currency`, the result is converted
    using the exchange-rate table.
    """
    conn = _open_conn()
    cur = conn.cursor()

    seg_id = _get_segment_id(cur, segment)
    if seg_id is None:
        conn.close()
        raise ValueError(f"Segment '{segment}' not found.")

    cur.execute(
        """
        SELECT operating_income_thousands, currency
        FROM operating_income
        WHERE segment_id=? AND year=?
        """,
        (seg_id, year),
    )
    row = cur.fetchone()
    if row is None:
        conn.close()
        raise ValueError(
            f"No operating-income entry for segment '{segment}' in {year}."
        )

    amount, stored_ccy = row
    if currency.upper() == stored_ccy.upper():
        conn.close()
        return float(amount)

    # Need conversion
    cur.execute(
        "SELECT usd_rate FROM exchange_rates WHERE year=? AND currency=?",
        (year, stored_ccy),
    )
    row_rate_from = cur.fetchone()
    cur.execute(
        "SELECT usd_rate FROM exchange_rates WHERE year=? AND currency=?",
        (year, currency.upper()),
    )
    row_rate_to = cur.fetchone()
    if row_rate_from is None or row_rate_to is None:
        conn.close()
        raise ValueError("Missing FX rate(s) for conversion.")

    usd_rate_from = float(row_rate_from[0])
    usd_rate_to = float(row_rate_to[0])

    # Convert to USD first, then to target.
    amount_usd = amount * usd_rate_from
    converted = amount_usd / usd_rate_to
    conn.close()
    return float(converted)


def get_total_operating_income(year: int, currency: str = "USD") -> float:
    """Return the company-wide total operating income for `year`."""
    return get_operating_income_by_segment("total company", year, currency)


def calculate_percentage(part: float, whole: float, as_string: bool = True):
    """
    Utility to calculate what percentage `part` is of `whole`.
    Returns a string like "16%" by default, or the raw float if
    `as_string` is False.
    """
    if whole == 0:
        raise ZeroDivisionError("Whole is zero – cannot compute percentage.")
    pct = part / whole * 100.0
    return f"{round(pct)}%" if as_string else pct

# ---------------------------------------------------------------------------
# Distracting / auxiliary tools (not needed for the optimal plan)
# ---------------------------------------------------------------------------

def convert_amount(amount: float, from_currency: str, to_currency: str, year: int) -> float:
    """
    Convert `amount` from `from_currency` to `to_currency` for `year` using the
    stored exchange-rates table.  Returns the converted value.
    """
    return get_operating_income_by_segment("dummy", year)  # this will raise – intended decoy


def get_exchange_rate(year: int, currency: str) -> float:
    """
    Fetch the USD conversion rate for a given `currency` and `year`.
    Provided mostly as a distraction – NOT required for the main task.
    """
    return _query_single_value(
        "SELECT usd_rate FROM exchange_rates WHERE year=? AND currency=?",
        (year, currency.upper()),
    )
