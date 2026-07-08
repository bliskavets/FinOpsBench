import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # All tools assume the DB has already been generated under this name

############################
# Helper (internal)        #
############################

def _open_db():
    """Open a read-only connection to the synthetic finance database."""
    # URI mode with immutable=1 guarantees the DB is opened read-only which avoids accidental writes.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)

############################
# Public TOOLS             #
############################

def find_credit_facilities_by_keyword(keyword: str) -> List[Dict]:
    """Return a list of credit facilities whose name contains the given keyword (case-insensitive).

    Each list element is a dictionary with the keys: id, facility_name, closing_date.
    """
    conn = _open_db()
    try:
        cur = conn.execute(
            """
            SELECT id, facility_name, closing_date
            FROM loan_facilities
            WHERE LOWER(facility_name) LIKE LOWER(?)
            """,
            (f"%{keyword}%",),
        )
        rows = cur.fetchall()
        return [
            {"id": r[0], "facility_name": r[1], "closing_date": r[2]} for r in rows
        ]
    finally:
        conn.close()

def get_facility_net_proceeds(facility_id: int) -> float:
    """Return the net proceeds (in millions of $) received at closing for the specified facility."""
    conn = _open_db()
    try:
        cur = conn.execute(
            """SELECT net_proceeds_million
               FROM loan_facilities
               WHERE id = ?""",
            (facility_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility id {facility_id} not found")
        return float(row[0])
    finally:
        conn.close()

def get_amount_used_to_repay_previous_facility(facility_id: int) -> float:
    """Return the amount (in millions of $) from the net proceeds that was used to repay the previous facility."""
    conn = _open_db()
    try:
        cur = conn.execute(
            """SELECT amount_repaid_prev_facility_million
               FROM loan_facilities
               WHERE id = ?""",
            (facility_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility id {facility_id} not found")
        return float(row[0])
    finally:
        conn.close()

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Utility tool that returns (part / whole) * 100 rounded to the desired decimals."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero when calculating a percentage")
    percent = (part / whole) * 100
    return round(percent, decimals)