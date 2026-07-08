import sqlite3
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db"))

def _open_conn():
    """Open a read-write connection to the synthetic DB (creates helpful error
    if the DB is missing)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB file '{_DB_PATH}' not found. Did you run the generator?"
        )
    return sqlite3.connect(_DB_PATH)

# =============================================================================
# TOOL 1 ----------------------------------------------------------------------
# =============================================================================

def get_merger_id(merger_name: str) -> Optional[int]:
    """Return the unique identifier (primary key) of a merger given its
    *human-readable* name (case-insensitive).  If the merger does not exist,
    ``None`` is returned instead of raising an error.

    Example:
        >>> get_merger_id("Certegy")
        1
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM mergers WHERE lower(name)=lower(?)", (merger_name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# =============================================================================
# TOOL 2 ----------------------------------------------------------------------
# =============================================================================

def list_instruments_for_merger(merger_id: int) -> List[int]:
    """Given a *merger_id* (primary key in table ``mergers``), return a list of
    ``instrument`` ids that originate from that merger.

    Example:
        >>> list_instruments_for_merger(1)
        [3]
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM instruments WHERE merger_id = ?", (merger_id,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

# =============================================================================
# TOOL 3 ----------------------------------------------------------------------
# =============================================================================

def get_instrument_info(instrument_id: int) -> Dict[str, Any]:
    """Fetch core attributes of a debt instrument.  The returned dictionary has
    the keys:
        - principal_musd : float  (principal in *millions* of USD)
        - maturity_year  : int
        - payment_freq   : str  (e.g. 'semi-annual')
        - description    : str
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT principal_musd, maturity_year, payment_freq, description
           FROM instruments
          WHERE id = ?""",
        (instrument_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Instrument id {instrument_id} not found.")
    return {
        "principal_musd": row[0],
        "maturity_year": row[1],
        "payment_freq": row[2],
        "description": row[3],
    }

# =============================================================================
# TOOL 4 ----------------------------------------------------------------------
# =============================================================================

def list_coupon_ids(instrument_id: int, coupon_type: Optional[str] = None) -> List[int]:
    """Return the ids of coupon schedule rows for the specified *instrument_id*.
    If *coupon_type* (either 'fixed' or 'floating') is given, the output is
    filtered to coupons of that type only.
    """
    conn = _open_conn()
    cur = conn.cursor()
    if coupon_type is None:
        cur.execute("SELECT id FROM coupons WHERE instrument_id = ?", (instrument_id,))
    else:
        cur.execute(
            "SELECT id FROM coupons WHERE instrument_id = ? AND lower(type)=lower(?)",
            (instrument_id, coupon_type),
        )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

# =============================================================================
# TOOL 5 ----------------------------------------------------------------------
# =============================================================================

def get_coupon_details(coupon_id: int) -> Dict[str, Any]:
    """Retrieve detailed information for a single coupon row.  The returned dict
    has keys:
        - rate_percent : float   (annual coupon rate, %)
        - start_year   : int
        - end_year     : int
        - type         : str    ('fixed' / 'floating')
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT rate_percent, start_year, end_year, type FROM coupons WHERE id = ?",
        (coupon_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Coupon id {coupon_id} not found.")
    return {
        "rate_percent": row[0],
        "start_year": row[1],
        "end_year": row[2],
        "type": row[3],
    }

# =============================================================================
# TOOL 6 (utility) ------------------------------------------------------------
# =============================================================================

def compute_annual_interest(principal_musd: float, coupon_percent: float) -> float:
    """Compute yearly interest expense (millions of USD) from *principal* and
    *coupon_percent*.  The result is rounded to 2 decimal places.
    """
    return round(principal_musd * coupon_percent / 100.0, 2)

# =============================================================================
# TOOL 7 (distractor) ----------------------------------------------------------
# =============================================================================

def list_hedge_positions(instrument_id: int) -> List[Dict[str, Any]]:
    """Return derivative hedge contracts tied to the instrument – entirely
    optional for solving the main task but provided as extra context.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT derivative_type, fixed_rate, notional_musd, start_year, end_year
           FROM hedges
          WHERE instrument_id = ?""",
        (instrument_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "derivative_type": r[0],
            "fixed_rate": r[1],
            "notional_musd": r[2],
            "start_year": r[3],
            "end_year": r[4],
        }
        for r in rows
    ]

# =============================================================================
# TOOL 8 (distractor) ----------------------------------------------------------
# =============================================================================

def list_all_mergers() -> List[str]:
    """Return alphabetically sorted names of all mergers in the database. Mostly
    a distraction / exploration helper.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM mergers ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]
