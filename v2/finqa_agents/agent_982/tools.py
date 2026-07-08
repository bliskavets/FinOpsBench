import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path to the SQLite database


def get_available_foreign_cash_report_dates(db_path: str = DB_PATH) -> List[str]:
    """
    Return all report dates (ISO strings yyyy-mm-dd) for which the company
    disclosed the amount of cash, cash equivalents, and short-term investments
    held by its foreign subsidiaries.
    The dates are returned in ascending order.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT report_date FROM foreign_cash_holdings ORDER BY report_date ASC;"
    )
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_foreign_cash_amount(report_date: str, db_path: str = DB_PATH) -> float:
    """
    Given a report_date (ISO string yyyy-mm-dd), return the amount (in billions
    of USD) of cash, cash equivalents, and short-term investments that were
    held by foreign subsidiaries on that date.
    Raises ValueError if the date is not found.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT amount_billion FROM foreign_cash_holdings WHERE report_date = ?;",
        (report_date,),
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No foreign cash data for date {report_date}")
    return float(row[0])


def compute_difference(later_amount: float, earlier_amount: float) -> float:
    """
    Compute the increase (positive number) or decrease (negative number) between
    two monetary amounts (both in billions). The result is rounded to one
    decimal place to match reporting precision.
    """
    return round(later_amount - earlier_amount, 1)
