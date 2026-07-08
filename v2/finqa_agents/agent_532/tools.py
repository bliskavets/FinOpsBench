import sqlite3
from typing import List, Dict, Any
from pathlib import Path

###############################################################################
# Helper – we keep the location of the synthetic DB in one place.
###############################################################################
DEFAULT_DB_PATH = Path("synthetic_finance.db")


###############################################################################
# Tool 1: Retrieve employee-attested shares by quarter
###############################################################################

def get_employee_attested_shares(quarter: str) -> int:  # noqa: D401 – imperative mood for tools
    """
    Return the number of shares that employees delivered or attested to UPC in the
    specified *quarter* (e.g. "Q4 2007") in order to pay stock-option exercise
    prices and related tax/withholding obligations.
    """
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT employee_attested_shares
            FROM employee_attested_info
            WHERE quarter = ?;
            """,
            (quarter,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No employee-attested data found for quarter: {quarter}")
        return int(row[0])
    finally:
        conn.close()


###############################################################################
# Tool 2: Retrieve monthly share-repurchase totals for a given quarter
###############################################################################

def get_monthly_total_shares_purchased(quarter: str) -> List[int]:  # noqa: D401
    """
    Return a list with the *total number of shares purchased* in each month that
    belongs to the supplied *quarter* (e.g. "Q4 2007").  The values are raw
    share counts (integers).  Use this data to aggregate quarterly totals or to
    perform month-level analyses.
    """
    # Very light mapping quarter -> months suffix to keep the DB simple.
    quarter_month_keywords = {
        "Q1": ["Jan", "Feb", "Mar"],
        "Q2": ["Apr", "May", "Jun"],
        "Q3": ["Jul", "Aug", "Sep"],
        "Q4": ["Oct", "Nov", "Dec"],
    }

    try:
        q_part, year_part = quarter.split()
    except ValueError as exc:
        raise ValueError("Quarter must be in format 'Q# YYYY', e.g. 'Q4 2007'") from exc

    months = quarter_month_keywords.get(q_part.upper())
    if months is None:
        raise ValueError(f"Unrecognised quarter component in '{quarter}'")

    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        cur = conn.cursor()
        placeholders = ",".join("?" for _ in months)
        sql = (
            f"""
            SELECT total_shares_purchased
            FROM share_repurchases_monthly
            WHERE period LIKE ? AND (
                " + " OR ".join(["period LIKE ?" for _ in months]) + "
            );
            """
        )
        # First placeholder covers the year (e.g. "%2007%"), the rest the months
        params = [f"%{year_part}%"] + [f"%{m}%" for m in months]
        cur.execute(sql, params)
        rows = cur.fetchall()
        # Return plain ints
        return [int(r[0]) for r in rows]
    finally:
        conn.close()