import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"

############################
# Dividend-related tools   #
############################

def list_available_dividend_years() -> List[int]:
    """
    Return a list with all fiscal years for which a cash-dividend amount is
    stored in the finance database.  The list is sorted in ascending order.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM dividends ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_declared_cash_dividend(year: int) -> Union[float, None]:
    """
    Given a fiscal year, return the cash dividends declared that year expressed
    in millions of U.S. dollars. If the year is not found in the database,
    the function returns None.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount_million FROM dividends WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
