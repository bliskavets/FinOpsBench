import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Tools for the agent (initial – non-augmented version)
###########################################################################

def _fetch_dividend_row(company: str, year: int):
    """Internal helper to fetch a single dividend disclosure row (dict)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            """
            SELECT total_dividend_billion, per_share_dividend
            FROM dividends
            WHERE company = ? AND year = ?
            """,
            (company, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No dividend data for {company} {year}")
        return dict(row)
    finally:
        conn.close()


def get_total_dividend_billion(company: str, year: int) -> float:
    """
    Return the total amount of dividends declared for the given company and
    calendar year, expressed in *billions* of U.S. dollars.
    Example output: 2.0  (meaning USD 2.0 billion)
    """
    return _fetch_dividend_row(company, year)["total_dividend_billion"]


def get_dividend_per_share(company: str, year: int) -> float:
    """
    Return the cash dividend *per common share* declared for the given company
    and calendar year, expressed in U.S. dollars (e.g. 6.77 means $6.77 per share).
    """
    return _fetch_dividend_row(company, year)["per_share_dividend"]


def convert_billions_to_dollars(amount_in_billions: float) -> float:
    """
    Utility – convert an amount expressed in *billions* of dollars to plain
    dollars.  For instance, 2.0 ➜ 2_000_000_000.0
    """
    return amount_in_billions * 1_000_000_000


def convert_to_millions(raw_number: float) -> float:
    """
    Utility – convert a raw numeric quantity (e.g. number of shares) into its
    *millions* representation.  Example: 295,400,000 ➜ 295.4
    """
    return raw_number / 1_000_000
