import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} was not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )


def _parse_date(date_str: str) -> datetime:
    """Parse a date expressed like 'may 27 2014' (case–insensitive)."""
    parts = date_str.strip().split()
    if not parts:
        raise ValueError("Empty date string provided to _parse_date().")
    parts[0] = parts[0].capitalize()  # ensure month is capitalised
    fixed = " ".join(parts)
    return datetime.strptime(fixed, "%B %d %Y")


# ---------------------------------------------------------------------------
# Public tools that an autonomous agent can invoke
# ---------------------------------------------------------------------------

def get_dividends_on_or_before(cutoff_date: str) -> List[Dict[str, Any]]:
    """Return every dividend whose record date is on or before *cutoff_date*.

    Parameters
    ----------
    cutoff_date: str
        A date string such as 'May 30 2014'.  The comparison is done against
        the *record_date* of each dividend.

    Returns
    -------
    List[dict]
        Each dict contains:
            - id (int)
            - amount_per_share (float)
            - declaration_date (str)
            - record_date (str)
            - payment_date (str)
    """
    _ensure_db_exists()

    cutoff_dt = _parse_date(cutoff_date)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT id, amount_per_share, declaration_date, record_date, payment_date FROM dividends")
    rows = cur.fetchall()
    conn.close()

    eligible = []
    for row in rows:
        (d_id, amount, decl_date, rec_date, pay_date) = row
        if _parse_date(rec_date) <= cutoff_dt:
            eligible.append(
                {
                    "id": d_id,
                    "amount_per_share": amount,
                    "declaration_date": decl_date,
                    "record_date": rec_date,
                    "payment_date": pay_date,
                }
            )
    # Sort by the actual datetime ascending (oldest first) for deterministic output
    eligible.sort(key=lambda r: _parse_date(r["record_date"]))
    return eligible


def calculate_total_dividend(amount_per_share: float, number_of_shares: int) -> float:
    """Simple helper tool that multiplies *amount_per_share* by *number_of_shares*.

    Although trivial, providing it as a separate tool forces the agent to perform
    an additional step (retrieve amount first, then compute total), creating a
    multi-hop reasoning chain.
    """
    if number_of_shares < 0:
        raise ValueError("Number of shares must be non-negative.")
    return round(amount_per_share * number_of_shares, 4)  # 4-dp precision