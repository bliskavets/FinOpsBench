import os
import sqlite3
from typing import List, Dict, Tuple, Optional

"""
Extended tools that sit on top of the *augmented* synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The schema is intentionally normalised, therefore answering questions usually requires
several hops – e.g. find the company ➜ locate programme ➜ fetch period ➜ obtain the
needed numbers.

Only high-level helper functions are exposed here – **no arbitrary SQL**.  A couple of
additional tools provide irrelevant information, making the environment more realistic
(and potentially more confusing for an unwary agent).

Environment variable
--------------------
FINANCE_DB_PATH  – optional – path to the SQLite DB file (default: `synthetic_finance.db`).
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# ---------------------------------------------------------------------------
# Top-level catalogue tools (exploration helpers)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all companies that have at least one repurchase programme."""
    with _conn() as cx:
        cur = cx.execute("SELECT DISTINCT company FROM repurchase_programs ORDER BY company;")
        return [row["company"] for row in cur.fetchall()]


def list_programmes_for_company(company: str) -> List[Tuple[int, str]]:
    """For a given company, return a list of tuples (programme_id, programme_name)."""
    with _conn() as cx:
        cur = cx.execute(
            "SELECT id, program_name FROM repurchase_programs WHERE company = ? ORDER BY id;",
            (company,),
        )
        return [(row["id"], row["program_name"]) for row in cur.fetchall()]


def list_period_labels_for_programme(programme_id: int) -> List[str]:
    """Return human-readable labels of all periods attached to the given programme."""
    with _conn() as cx:
        cur = cx.execute(
            "SELECT label FROM repurchase_periods WHERE program_id = ? ORDER BY id;",
            (programme_id,),
        )
        return [row["label"] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Mid-level lookup helpers
# ---------------------------------------------------------------------------

def get_programme_id(company: str, programme_name: str) -> Optional[int]:
    """Return the integer ID of the programme, or None if not found."""
    with _conn() as cx:
        cur = cx.execute(
            "SELECT id FROM repurchase_programs WHERE company = ? AND program_name = ?;",
            (company, programme_name),
        )
        row = cur.fetchone()
        return None if row is None else int(row["id"])


def get_period_id(label: str) -> Optional[int]:
    """Return the integer ID of a period given its label (unique across DB)."""
    with _conn() as cx:
        cur = cx.execute("SELECT id FROM repurchase_periods WHERE label = ?;", (label,))
        row = cur.fetchone()
        return None if row is None else int(row["id"])

# ---------------------------------------------------------------------------
# Numeric value retrieval
# ---------------------------------------------------------------------------

def get_average_price(period_id: int) -> float:
    """Retrieve the average execution price (USD) for the specified period."""
    with _conn() as cx:
        cur = cx.execute(
            "SELECT avg_price_usd FROM period_avg_prices WHERE period_id = ?;",
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Average price for period_id={period_id} not found.")
        return float(row["avg_price_usd"])


def get_remaining_authorised_usd(period_id: int) -> float:
    """Return remaining authorised buy-back value (USD) at end of the given period."""
    with _conn() as cx:
        cur = cx.execute(
            "SELECT remaining_usd FROM period_remaining_authorisation WHERE period_id = ?;",
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Remaining authorisation for period_id={period_id} not found.")
        return float(row["remaining_usd"])

# ---------------------------------------------------------------------------
# Computational helper (domain-agnostic)
# ---------------------------------------------------------------------------

def calculate_possible_share_count(max_value_usd: float, average_price_usd: float) -> int:
    """Given a dollar value and average share price, return the approx integer number of shares."""
    if average_price_usd <= 0:
        raise ValueError("Average price must be positive.")
    return int(round(max_value_usd / average_price_usd))

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not needed for the final answer)
# ---------------------------------------------------------------------------

def list_daily_transactions(period_label: str) -> List[Dict]:
    """Return a list of daily transaction dicts for a given period label (if any)."""
    pid = get_period_id(period_label)
    if pid is None:
        raise ValueError(f"Unknown period label '{period_label}'.")
    with _conn() as cx:
        cur = cx.execute(
            "SELECT txn_date, shares, price_usd FROM daily_transactions WHERE period_id = ? ORDER BY txn_date;",
            (pid,),
        )
        return [dict(row) for row in cur.fetchall()]


__all__ = [
    # exploration
    "list_companies",
    "list_programmes_for_company",
    "list_period_labels_for_programme",
    # lookups
    "get_programme_id",
    "get_period_id",
    # numeric fetch
    "get_average_price",
    "get_remaining_authorised_usd",
    # compute
    "calculate_possible_share_count",
    # distraction
    "list_daily_transactions",
]
