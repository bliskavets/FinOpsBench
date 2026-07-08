import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # the database file created by synthetic_db_generator.py


def _fetch_one(query: str, params: Tuple) -> Optional[float]:
    """Internal helper to grab a single float result from the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools – these functions will be exposed to the agent.
# ---------------------------------------------------------------------------

def list_available_report_dates() -> List[str]:
    """
    Return all report_date values present in the commodity_derivatives table.

    Output example:
        ["2018-05-27", "2017-05-28", ...]
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT report_date FROM commodity_derivatives ORDER BY report_date DESC;")
        return [row[0] for row in cur.fetchall()]


def get_total_net_notional(report_date: str) -> float:
    """
    Given a specific report date (ISO-8601: YYYY-MM-DD), return the total net
    notional value of commodity derivatives for that date, expressed in
    millions of USD.
    """
    query = """SELECT net_notional FROM commodity_derivatives WHERE report_date = ?;"""
    result = _fetch_one(query, (report_date,))
    if result is None:
        raise ValueError(f"No net_notional information found for date {report_date}.")
    return result


def get_agriculture_related_notional(report_date: str) -> float:
    """
    Given a specific report date (ISO-8601: YYYY-MM-DD), return the portion of
    net notional value that is related to agricultural inputs, expressed in
    millions of USD.
    """
    query = "SELECT ag_inputs FROM commodity_derivatives WHERE report_date = ?;"
    result = _fetch_one(query, (report_date,))
    if result is None:
        raise ValueError(f"No agricultural inputs information found for date {report_date}.")
    return result
