"""tools_augmented.py – High-level interfaces over the augmented synthetic DB
-----------------------------------------------------------------
This module exposes a richer collection of tools that an LLM agent can
combine in order to derive answers.  The tools intentionally provide
information in small, composable pieces so that multi-hop reasoning is
required.

Only a subset of the tools are actually useful to solve the target
question (total cash spent on stock repurchases in November 2005),
while the rest constitute plausible but ultimately irrelevant
alternatives that may lure naïve agents off course.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _iso(date_like: str) -> str:
    """Normalise *date_like* to ISO-8601 (YYYY-MM-DD).

    Accepts either ISO already or US "MM/DD/YY"/"MM/DD/YYYY".
    """
    date_like = date_like.strip()
    if "-" in date_like:  # assume already ISO
        return date_like

    mm, dd, yy = date_like.split("/")
    if len(yy) == 2:
        yy = "20" + yy  # crude century handling (21st-century data only)
    return f"{yy}-{int(mm):02d}-{int(dd):02d}"


def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# TOOL 1 ---------------------------------------------------------------------

def find_repurchase_programs(start_announcement: str, end_announcement: str) -> List[Dict]:
    """Return repurchase programmes announced within the given date window.

    Parameters
    ----------
    start_announcement, end_announcement : str
        Inclusive bounds for *announcement_date*.
    """
    start_iso, end_iso = _iso(start_announcement), _iso(end_announcement)

    rows = _run_query(
        """
        SELECT program_id, announcement_date, authorization_amount_mm, description
        FROM repurchase_programs
        WHERE announcement_date BETWEEN ? AND ?
        """,
        (start_iso, end_iso),
    )

    return [
        {
            "program_id": r[0],
            "announcement_date": r[1],
            "authorization_amount_mm": float(r[2]),
            "description": r[3],
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# TOOL 2 ---------------------------------------------------------------------

def get_transactions_for_program(program_id: int, start_date: str, end_date: str) -> List[Dict]:
    """Return share-repurchase transactions for *program_id* within *start_date* – *end_date*.

    The function does *not* aggregate; it returns one element per trade
    day, forcing the caller to perform its own summation if needed.
    """
    start_iso, end_iso = _iso(start_date), _iso(end_date)

    rows = _run_query(
        """
        SELECT trade_date, shares_purchased, price_per_share
        FROM repurchase_transactions
        WHERE program_id = ? AND trade_date BETWEEN ? AND ?
        """,
        (program_id, start_iso, end_iso),
    )

    return [
        {
            "trade_date": r[0],
            "shares_purchased": int(r[1]),
            "price_per_share": float(r[2]),
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# TOOL 3 ---------------------------------------------------------------------

def calculate_cash_for_transactions(txns: List[Dict]) -> float:
    """Compute the *total* cash consideration (in dollars) for a list of transactions."""
    return sum(t["shares_purchased"] * t["price_per_share"] for t in txns)

# ---------------------------------------------------------------------------
# TOOL 4 ---------------------------------------------------------------------

def dollars_to_millions(amount_dollars: float, ndigits: int = 1) -> float:
    """Helper to convert dollars → millions, rounded to *ndigits* decimals."""
    return round(amount_dollars / 1_000_000, ndigits)

# ---------------------------------------------------------------------------
# TOOL 5 (noise) -------------------------------------------------------------

def get_warrant_exercises_between(start_date: str, end_date: str) -> List[Dict]:
    """Return warrant exercises executed in the specified window.

    This tool is *irrelevant* for answering the November-2005 repurchase
    cash question, but it is included to increase the branching factor.
    """
    start_iso, end_iso = _iso(start_date), _iso(end_date)

    rows = _run_query(
        """
        SELECT exercise_date, shares_issued, cash_received
        FROM warrant_exercises
        WHERE exercise_date BETWEEN ? AND ?
        """,
        (start_iso, end_iso),
    )

    return [
        {
            "exercise_date": r[0],
            "shares_issued": int(r[1]),
            "cash_received": float(r[2]),
        }
        for r in rows
    ]

# ---------------------------------------------------------------------------
# TOOL 6 (noise) -------------------------------------------------------------

def get_program_remaining_authorization(program_id: int) -> float:
    """Return the remaining dollar value (in millions) that can be spent under *program_id*.

    Calculated as *authorization* – *cash spent so far*.
    This is a plausible yet unnecessary tool for the current target query.
    """
    # Fetch initial authorisation
    prog_row = _run_query(
        "SELECT authorization_amount_mm FROM repurchase_programs WHERE program_id = ?;",
        (program_id,),
    )
    if not prog_row:
        raise ValueError(f"Program ID {program_id} not found")
    authorization_mm = float(prog_row[0][0])

    # Sum cash spent so far
    cash_spent_dollars = calculate_cash_for_transactions(
        get_transactions_for_program(program_id, "1900-01-01", "2100-12-31")
    )

    remaining_dollars = authorization_mm * 1_000_000 - cash_spent_dollars
    return round(remaining_dollars / 1_000_000, 1)
