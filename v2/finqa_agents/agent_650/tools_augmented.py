"""tools_augmented.py

Extended set of helper tools that operate on the augmented synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Preserve a clean abstraction layer so that agents **never** have to
    craft raw SQL queries.  All interaction with the underlying SQLite
    DB must flow through these helper functions.

2.  Enable multi-hop retrieval of the ground-truth facts needed to answer
    the target question:

       «What percentage of the first-quarter dividend is the
        fourth-quarter dividend?»

    The critical information path is therefore:

      ticker ("XYZ") → company_id → yearly dividend events →
      individual quarters → percentage calculation.

3.  Increase the branching factor by exposing additional, tempting
    (yet ultimately irrelevant) tools that work on other parts of the
    schema or on a different company.  Those tools act as decoys for
    less disciplined agents while remaining fully functional.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Union

DB_PATH = "synthetic_finance.db"

###############################################################################
# CORE TOOLS – required (directly or indirectly) for obtaining the answer
###############################################################################

def find_company_id_by_ticker(ticker: str, db_path: str = DB_PATH) -> int:
    """Return the internal *company_id* that corresponds to *ticker*.

    Parameters
    ----------
    ticker : str
        Stock-market ticker symbol, e.g. "XYZ".
    db_path : str, optional
        Location of the SQLite database.

    Raises
    ------
    ValueError
        If the ticker symbol does not exist in the *companies* table.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE ticker = ?;", (ticker,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Ticker '{ticker}' not found in companies table.")
    return int(row[0])


def list_dividend_events_for_year(
    company_id: int,
    year: int,
    db_path: str = DB_PATH,
) -> List[Dict[str, Union[str, float]]]:
    """Retrieve **all** dividend events for *company_id* occurring in *year*.

    Returns a list of dictionaries sorted by *declaration_date* (oldest→newest)
    with the following keys:
        amount            – dividend per share (float)
        declaration_date  – ISO date string "YYYY-MM-DD"

    Notes
    -----
    The caller is responsible for inferring quarters from the declaration
    date if required.  This intentional design choice forces an additional
    reasoning hop.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount, declaration_date
        FROM   dividend_events
        WHERE  company_id = ?
          AND  declaration_date BETWEEN ? AND ?
        ORDER BY declaration_date ASC;
        """,
        (
            company_id,
            f"{year}-01-01",
            f"{year}-12-31",
        ),
    )
    rows = cur.fetchall()
    conn.close()

    # Convert to list of dicts for ergonomic downstream processing
    return [
        {"amount": float(amount), "declaration_date": decl_date}
        for amount, decl_date in rows
    ]


def quarter_from_date(date_iso: str) -> int:
    """Given an ISO date string (YYYY-MM-DD) return the calendar quarter (1-4)."""
    month = int(date_iso[5:7])
    return (month - 1) // 3 + 1


def compute_percentage_truncate(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Compute *numerator* / *denominator* as a percentage, truncate decimals.

    Behaviour mirrors the disclosure format used in the scenario narrative:
    decimals are discarded (158.8… → "158%").
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero in percentage calculation.")
    pct = (float(numerator) / float(denominator)) * 100.0
    return f"{int(pct)}%"

###############################################################################
# SUPPLEMENTARY / DISTRACTION TOOLS – fully functional but not required
###############################################################################

def get_latest_dividend_amount(company_id: int, db_path: str = DB_PATH) -> float:
    """Return the most recent dividend *amount* (any year) for the company."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM   dividend_events
        WHERE  company_id = ?
        ORDER BY declaration_date DESC
        LIMIT 1;
        """,
        (company_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("Company has no recorded dividends.")
    return float(row[0])


def get_corporate_actions(company_id: int, db_path: str = DB_PATH) -> List[Tuple[str, str, Union[float, None]]]:
    """Return a list of (action_type, announcement_date, notional_amount)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT action_type, announcement_date, notional_amount
        FROM   corporate_actions
        WHERE  company_id = ?
        ORDER BY announcement_date ASC;
        """,
        (company_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Convenience constants
###############################################################################

# Primary company under analysis for the public question
PRIMARY_TICKER = "XYZ"
