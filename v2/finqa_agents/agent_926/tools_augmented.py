"""
Tools for interacting with the *augmented* synthetic finance database.
All helper functions are intentionally a thin abstraction layer on top of SQL so
that a language-model agent must compose several of them to solve the task.

The full answer (percentage of vessels under construction over total purchase
price for the Eastern Echo deal) can be derived with at least three tool
invocations:

1. acquisition_id = get_acquisition_id_from_target("Eastern Echo Holding PLC")
2. part         = get_purchase_price_item_amount(acquisition_id,
                                                "vessels under construction")
3. whole_usd    = get_total_purchase_price_usd(acquisition_id)
4. percentage   = calculate_percentage(part, whole_usd, decimals=1)

Many other convenience / discovery helpers are included to increase the search
space and make the environment less trivial.
"""

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # generator scripts will create the DB here

# ---------------------------------------------------------------------------
# Internal utility helpers (not meant to be used directly by the agent)
# ---------------------------------------------------------------------------


def _connect(db_path: str = DB_PATH):
    """Open a *read-only* SQLite connection."""
    # SQLite has no dedicated read-only flag pre-3.35, but we can open normally
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Discovery / navigation tools
# ---------------------------------------------------------------------------


def list_all_company_names() -> List[str]:
    """Return alphabetically sorted legal names for every company in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT legal_name FROM companies ORDER BY legal_name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_all_acquisitions() -> List[str]:
    """Return textual descriptions of all acquisitions (acquirer -> target)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id, c1.legal_name, c2.legal_name
        FROM acquisitions a
        JOIN companies c1 ON c1.id = a.acquirer_id
        JOIN companies c2 ON c2.id = a.target_id
        ORDER BY a.id;
        """
    )
    rows = cur.fetchall()
    conn.close()
    # Human-readable strings e.g. "Schlumberger Limited -> Eastern Echo Holding PLC"
    return [f"{r[1]} -> {r[2]}" for r in rows]


def get_acquisition_id_from_target(target_company_name: str) -> Optional[int]:
    """Return acquisition.id where *target* company matches the given name."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id
        FROM acquisitions a
        JOIN companies c ON c.id = a.target_id
        WHERE LOWER(c.legal_name) = LOWER(?);
        """,
        (target_company_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


# ---------------------------------------------------------------------------
# Financial fact-retrieval tools
# ---------------------------------------------------------------------------


def get_purchase_price_item_amount(acquisition_id: int, item_name: str) -> Optional[float]:
    """Return *amount_local* for a specific allocation item in an acquisition."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_local
        FROM purchase_price_items
        WHERE acquisition_id = ? AND LOWER(item_name) = LOWER(?);
        """,
        (acquisition_id, item_name),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def get_total_purchase_price_local(acquisition_id: int) -> Optional[float]:
    """Return total_purchase_price_local for the acquisition (no currency conversion)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT total_purchase_price_local FROM acquisitions WHERE id = ?;",
        (acquisition_id,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def get_acquisition_currency(acquisition_id: int) -> Optional[str]:
    """Return the currency code (e.g. "USD") assigned to the acquisition."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT currency FROM acquisitions WHERE id = ?;", (acquisition_id,))
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _lookup_fx_rate(fx_date: str, currency: str) -> Optional[float]:
    """Internal helper – fetch USD conversion rate for given date & currency."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT usd_rate FROM currency_rates WHERE fx_date = ? AND currency = ?;",
        (fx_date, currency),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def get_total_purchase_price_usd(acquisition_id: int) -> Optional[float]:
    """Return total purchase price converted to USD using same-day FX if needed."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT total_purchase_price_local, currency, close_date FROM acquisitions WHERE id = ?;",
        (acquisition_id,),
    )
    row = cur.fetchone()
    if row is None:
        conn.close()
        return None
    local_amt, currency, close_date = row
    conn.close()

    if currency == "USD":
        return float(local_amt)

    # Try exact date first; if missing, fall back to *any* fx rate for that currency
    rate = _lookup_fx_rate(close_date, currency)
    if rate is None:
        conn = _connect()
        cur = conn.cursor()
        cur.execute(
            "SELECT usd_rate FROM currency_rates WHERE currency = ? ORDER BY fx_date DESC LIMIT 1;",
            (currency,),
        )
        r = cur.fetchone()
        conn.close()
        rate = None if r is None else float(r[0])

    if rate is None:
        return None

    return float(local_amt) * rate


# ---------------------------------------------------------------------------
# Convenience math helper
# ---------------------------------------------------------------------------


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return formatted percentage string such as "82.8%"."""
    if whole == 0:
        raise ValueError("Division by zero.")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"


# ---------------------------------------------------------------------------
# Additional *distractor* helpers (not needed for the core answer but useful
# for agent exploration and potential traps)
# ---------------------------------------------------------------------------


def list_all_allocation_items(acquisition_id: int) -> List[str]:
    """Return every item_name recorded for a given acquisition."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT item_name FROM purchase_price_items WHERE acquisition_id = ? ORDER BY item_name;",
        (acquisition_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_fx_rate_for_date(fx_date: str, currency: str) -> Optional[float]:
    """Expose raw FX rate so an agent might attempt manual conversions (trap)."""
    return _lookup_fx_rate(fx_date, currency)
