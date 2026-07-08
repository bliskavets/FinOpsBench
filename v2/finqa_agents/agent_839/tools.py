import sqlite3
from typing import Literal

DB_PATH = "synthetic_finance.db"


def fetch_principal_payment_for_year(year: str) -> int:
    """Return the principal repayment amount (whole dollars) for the given year.

    If the year does not exist in the database an exception is raised.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount FROM principal_repayments WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year '{year}' not found in principal repayments table.")
    return row[0]


def compare_numbers(num1: int, num2: int) -> Literal["first_greater", "second_greater", "equal"]:
    """Compare two integers and return a symbolic result.

    Returns one of:
      - "first_greater" if num1 > num2
      - "second_greater" if num2 > num1
      - "equal" if they are the same
    """
    if num1 > num2:
        return "first_greater"
    if num2 > num1:
        return "second_greater"
    return "equal"


def convert_comparison_to_yes_no(comparison: str) -> str:
    """Convert a symbolic comparison (output of compare_numbers) into a yes/no answer.

    According to the question we will interpret "first_greater" as "yes" and
    anything else as "no".
    """
    return "yes" if comparison == "first_greater" else "no"