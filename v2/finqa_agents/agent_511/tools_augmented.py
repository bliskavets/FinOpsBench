import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # Path created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_conn(path: str = DB_PATH):
    """Open a read-only SQLite connection (thread-safe for simple use-cases)."""
    return sqlite3.connect(path, check_same_thread=False)

# ---------------------------------------------------------------------------
# Public tool functions – these are the ONLY surface exposed to the agent
# ---------------------------------------------------------------------------

def list_acquisitions(month: int, year: int) -> List[Dict]:
    """
    Return basic information (id, target & announce date) for all acquisitions
    whose *announcement* date falls in the supplied calendar **month** and **year**.

    Parameters
    ----------
    month : int
        Month number (1-12)
    year : int
        Four-digit year (e.g. 2010)
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, target, announce_date
              FROM acquisitions
             WHERE strftime('%m', announce_date) = :mm
               AND strftime('%Y', announce_date) = :yy
             ORDER BY announce_date;
            """,
            {"mm": f"{month:02d}", "yy": str(year)},
        )
        rows = cur.fetchall()
        return [
            {"id": r[0], "target": r[1], "announce_date": r[2]} for r in rows
        ]
    finally:
        conn.close()


def get_ownership_details(acquisition_id: int) -> Dict:
    """
    Fetch the *ownership* block for the supplied acquisition.

    Returns a dict with keys:
        percent_acquired  – float (e.g. 65.0)
        seller            – str  (may be NULL)
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percent_acquired, COALESCE(seller, '')
              FROM ownership_changes
             WHERE acquisition_id = ?
             LIMIT 1;
            """,
            (acquisition_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No ownership record found for acquisition_id={acquisition_id}")
        return {"percent_acquired": row[0], "seller": row[1]}
    finally:
        conn.close()


def get_cash_consideration(acquisition_id: int, *, convert_to_usd: bool = True) -> Dict:
    """
    Retrieve the headline *cash consideration* for an acquisition.

    Returns a dict with keys:
        amount_millions – float
        currency        – str (ISO/short code)

    If `convert_to_usd=True` and the deal currency is not USD, a rudimentary FX
    conversion happens using a static illustrative rate table (for demo only).
    """
    fx_rates = {"USD": 1.0, "EUR": 1.2, "CNY": 0.15}

    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cash_consideration_musd, deal_currency
              FROM acquisition_financials
             WHERE acquisition_id = ?
             LIMIT 1;
            """,
            (acquisition_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No financials found for acquisition_id={acquisition_id}")
        amt, curr = row
        if convert_to_usd and curr != "USD":
            if curr not in fx_rates:
                raise ValueError(f"Unknown FX rate for currency '{curr}'")
            amt = round(amt * fx_rates[curr], 2)
            curr = "USD"
        return {"amount_millions": amt, "currency": curr}
    finally:
        conn.close()


def list_acquisition_locations(acquisition_id: int) -> List[str]:
    """Return a list of human-readable location strings attached to the acquisition."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT country, region, city
              FROM acquisition_locations
             WHERE acquisition_id = ?;
            """,
            (acquisition_id,),
        )
        rows = cur.fetchall()
        return [", ".join(filter(None, r)) for r in rows]
    finally:
        conn.close()


def compute_implied_total_value(cash_consideration_musd: float, percent_acquired: float) -> float:
    """Compute the implied 100-percent enterprise value (in $ millions)."""
    if percent_acquired == 0:
        raise ZeroDivisionError("percent_acquired must be non-zero")
    return cash_consideration_musd / (percent_acquired / 100.0)

# ---------------------------------------------------------------------------
# Alias: extra utility that *looks* useful but is not necessary for the answer
# ---------------------------------------------------------------------------

def list_sellers_by_year(year: int) -> List[str]:
    """Return distinct seller names for acquisitions announced in a given year."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT COALESCE(oc.seller, '')
              FROM ownership_changes oc
              JOIN acquisitions a ON a.id = oc.acquisition_id
             WHERE strftime('%Y', a.announce_date) = :yr
             ORDER BY 1 COLLATE NOCASE;
            """,
            {"yr": str(year)},
        )
        rows = cur.fetchall()
        return [r[0] for r in rows if r[0]]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Export list recognised by agent frameworks
# ---------------------------------------------------------------------------
__all__ = [
    "list_acquisitions",
    "get_ownership_details",
    "get_cash_consideration",
    "compute_implied_total_value",
    "list_acquisition_locations",
    "list_sellers_by_year",
]