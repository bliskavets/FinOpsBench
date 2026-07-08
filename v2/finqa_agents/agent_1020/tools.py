import sqlite3
from pathlib import Path

# Path to the SQLite database generated in the previous step.  
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _fetch_amount(year: int, line_item: str) -> int:
    """Internal helper to fetch an amount (in thousands USD) for a given line item and fiscal year.
    Raises ValueError if the combination is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM prepaid_current_assets
        WHERE fiscal_year = ? AND line_item = ?
        """,
        (year, line_item),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for year {year} and line_item '{line_item}'.")
    return row[0]


def get_prepaid_income_tax(year: int) -> int:
    """Return the amount (in thousands USD) of Prepaid Income Tax for the specified fiscal year."""
    return _fetch_amount(year, "prepaid_income_tax")


def get_indirect_tax_receivables(year: int) -> int:
    """Return the amount (in thousands USD) of Value-Added Tax and other consumption tax receivables
    for the specified fiscal year."""
    return _fetch_amount(year, "value_added_tax_and_other_consumption_tax_receivables")


def get_total_prepaid_and_other_current_assets(year: int) -> int:
    """Return the total balance (in thousands USD) of Prepaid and Other Current Assets
    as of December 31 for the specified fiscal year."""
    return _fetch_amount(year, "balance_as_of_dec_31")
