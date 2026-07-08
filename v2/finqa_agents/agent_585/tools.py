import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _connect():
    """Internal helper to get a SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def list_share_classes(company_name: str) -> List[str]:
    """
    Return all share classes that exist for the given company.

    Example usage:
        >>> list_share_classes("Celanese")
        ["Series A Common Stock", "4.25% Convertible Perpetual Preferred Stock"]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT share_class
            FROM anticipated_dividends
            WHERE LOWER(company_name) = LOWER(?)
            ORDER BY share_class;
            """,
            (company_name,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_annual_dividend(company_name: str, share_class: str) -> float:
    """
    Given a company and a specific share class, return the anticipated *annual* cash
    dividend (in millions). If the pair is not found, raises a ValueError.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT annual_dividend_millions
            FROM anticipated_dividends
            WHERE LOWER(company_name) = LOWER(?)
              AND LOWER(share_class) = LOWER(?);
            """,
            (company_name, share_class),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No dividend found for {company_name} – {share_class}")
    return float(row[0])


def calculate_quarterly_dividend(annual_dividend_millions: float) -> float:
    """
    Utility tool that converts an annual dividend figure (in millions) to the
    corresponding dividend per quarter (in millions), simply dividing by 4.
    """
    return annual_dividend_millions / 4.0
