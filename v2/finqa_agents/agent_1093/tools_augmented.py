import sqlite3
from datetime import datetime
from typing import List, Optional, Tuple

"""
A richer, harder-to-navigate abstraction layer on top of the augmented
synthetic_finance.db.  Only a subset of these tools is actually needed to
arrive at the correct answer, but every tool looks potentially useful so
that an uninformed agent has to reason about which path to take.

Key tables (see generator):
  • yearly_commitments
  • long_term_commitments
  • period_mapping
  • commitments_totals
  • vendor_master / vendor_commitments (noise)
  • fx_rates (noise)
"""

DB_PATH = "synthetic_finance.db"


def _conn(db_path: Optional[str] = None):
    """Return a connection to SQLite DB (caller should close)."""
    return sqlite3.connect(db_path or DB_PATH)

# ---------------------------------------------------------------------------
# TOOLS THAT ARE *POTENTIALLY* USEFUL FOR THE QUESTION
# ---------------------------------------------------------------------------

def list_long_term_periods(db_path: Optional[str] = None) -> List[str]:
    """Return the list of human-readable period labels available for long-term commitments.

    Example result: ["thereafter", "beyond_2030", "open_ended"]
    """
    cur = _conn(db_path)
    rows = cur.execute("SELECT human_label FROM period_mapping ORDER BY human_label;").fetchall()
    cur.close()
    return [r[0] for r in rows]


def map_period_label_to_code(label: str, db_path: Optional[str] = None) -> str:
    """Translate a human label (e.g. "thereafter") into the internal period_code (e.g. "LT1")."""
    con = _conn(db_path)
    row = con.execute(
        "SELECT period_code FROM period_mapping WHERE human_label = ?;", (label,)
    ).fetchone()
    con.close()
    if row is None:
        raise ValueError(f"No period_code mapping found for human label '{label}'.")
    return row[0]


def get_long_term_commitment_amount(period_code: str, db_path: Optional[str] = None) -> float:
    """Return amount (in millions) associated with a given long-term period_code."""
    con = _conn(db_path)
    row = con.execute(
        "SELECT amount_millions FROM long_term_commitments WHERE period_code = ?;",
        (period_code,),
    ).fetchone()
    con.close()
    if row is None:
        raise ValueError(f"period_code '{period_code}' not present in long_term_commitments table.")
    return float(row[0])


def get_commitments_total(category: str = "enforceable_total", db_path: Optional[str] = None) -> float:
    """Return the grand total of purchase commitments for a specified disclosure category.

    By default returns "enforceable_total", which is the figure that ties
    to the SEC-filed footnote table.
    """
    con = _conn(db_path)
    row = con.execute(
        "SELECT total_millions FROM commitments_totals WHERE category = ?;", (category,)
    ).fetchone()
    con.close()
    if row is None:
        raise ValueError(f"Total for category '{category}' not found.")
    return float(row[0])

# ---------------------------------------------------------------------------
# SUPPORT / DISTRACTION TOOLS (not required for correct answer)
# ---------------------------------------------------------------------------

def get_yearly_commitment(year: int, db_path: Optional[str] = None) -> float:
    """Return amount (in millions) of commitments that fall in a specific fiscal year (2016-2020)."""
    con = _conn(db_path)
    row = con.execute(
        "SELECT amount_millions FROM yearly_commitments WHERE fiscal_year = ?;", (year,)
    ).fetchone()
    con.close()
    if row is None:
        raise ValueError(f"Year {year} not found in yearly_commitments.")
    return float(row[0])


def list_vendor_names(db_path: Optional[str] = None) -> List[str]:
    """Return names of all vendors (noise)."""
    con = _conn(db_path)
    rows = con.execute("SELECT vendor_name FROM vendor_master ORDER BY vendor_name;").fetchall()
    con.close()
    return [r[0] for r in rows]


def get_fx_rate(date: str, currency: str, db_path: Optional[str] = None) -> float:
    """Return FX rate for a given ISO date (YYYY-MM-DD) and currency code.  Noise only.

    Raises KeyError when no data exists.
    """
    # Validate date early
    try:
        datetime.fromisoformat(date)
    except ValueError:
        raise ValueError("date must be in ISO YYYY-MM-DD format")

    con = _conn(db_path)
    row = con.execute(
        "SELECT rate FROM fx_rates WHERE rate_date = ? AND currency = ?;", (date, currency)
    ).fetchone()
    con.close()
    if row is None:
        raise KeyError(f"No FX rate found for {currency} on {date}.")
    return float(row[0])