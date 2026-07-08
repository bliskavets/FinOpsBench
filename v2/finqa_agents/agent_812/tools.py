import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

################################################################################
# Helper (internal)                                                           #
################################################################################

def _connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

################################################################################
# Public tools (available to the agent)                                       #
################################################################################

def latest_redemption_amount_billion(fund_type: str, db_path: str = DB_PATH) -> Optional[float]:
    """
    Return the most recent redemption amount for the specified fund type in **billions** USD.
    If no redemption is found, returns None.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount_billion
            FROM   redemptions
            WHERE  fund_type = ?
            ORDER BY year_end DESC
            LIMIT 1;
            """,
            (fund_type.lower(),),
        )
        row = cur.fetchone()
        return None if row is None else row["amount_billion"]

def fund_fair_value_million(fund_type: str, year_end: int, db_path: str = DB_PATH) -> Optional[float]:
    """
    Return the fair value (in millions of USD) of the specified fund type at the given year end.
    If no value is found, returns None.
    Currently implemented for fund_type == "hedge".
    """
    if fund_type.lower() != "hedge":
        # Only hedge fund data are populated at this stage
        return None

    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT fair_value_million
            FROM   hedge_fund_holdings
            WHERE  year_end = ?
            LIMIT 1;
            """,
            (year_end,),
        )
        row = cur.fetchone()
        return None if row is None else row["fair_value_million"]

def convert_billion_to_million(amount_billion: float) -> float:
    """Converts an amount from billions to millions (1B = 1,000M)."""
    return amount_billion * 1000
