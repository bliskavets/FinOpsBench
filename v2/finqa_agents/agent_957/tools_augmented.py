"""
Tools – Augmented Version
=========================
These wrappers expose *only* carefully-scoped, high-level functions on top of the
augmented synthetic_finance.db produced by synthetic_db_generator_augmented.py.
The goal is to force an agent to perform several hops to recover the needed
numbers instead of giving it a direct, single-shot helper.

Key design choices
------------------
1. The data are split across three tables (companies → fiscal_years →
   income_statement_items).  Therefore, obtaining a metric requires at least two
   joins.  The tools deliberately mirror that separation.
2. Extra helper / distraction tools are provided so that the correct reasoning
   chain is not obvious.
"""
import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default path used throughout the environment

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the internal id for a given company name (case-insensitive).

    Example:
        cid = get_company_id("Entergy New Orleans")
    """
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM companies WHERE lower(name) = lower(?)",
            (company_name,),
        )
        res: Optional[int] = cur.fetchone()
    if res is None:
        raise ValueError(f"Company '{company_name}' not found in database")
    return int(res)


def get_company_sector(company_name: str) -> str:
    """Return the sector/industry a company operates in (useful distraction!)."""
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            "SELECT sector FROM companies WHERE lower(name) = lower(?)",
            (company_name,),
        )
        res = cur.fetchone()
    if res is None:
        raise ValueError("Company not found")
    return res


def list_company_years(company_name: str) -> List[int]:
    """Return a sorted list of fiscal years available for the specified company."""
    company_id = get_company_id(company_name)
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM fiscal_years WHERE company_id = ? ORDER BY year",
            (company_id,),
        )
        years = cur.fetchall()
    return list(map(int, years))


def get_fiscal_year_id(company_id: int, year: int) -> int:
    """Return the internal fiscal_years.id for the given company_id and year."""
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM fiscal_years WHERE company_id = ? AND year = ?",
            (company_id, year),
        )
        res = cur.fetchone()
    if res is None:
        raise ValueError(f"Fiscal year {year} for company_id {company_id} not found")
    return int(res)


def list_metrics_for_year(fiscal_year_id: int) -> List[str]:
    """Return all metric names stored for a given fiscal year record."""
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            "SELECT metric FROM income_statement_items WHERE fiscal_year_id = ?",
            (fiscal_year_id,),
        )
        metrics = cur.fetchall()
    return list(metrics)


def get_metric_amount_millions(fiscal_year_id: int, metric_name: str) -> float:
    """Retrieve the amount (in millions USD) for *one* metric of a fiscal year."""
    with _get_conn() as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM income_statement_items
            WHERE fiscal_year_id = ? AND lower(metric) = lower(?)
            """,
            (fiscal_year_id, metric_name),
        )
        res = cur.fetchone()
    if res is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for fiscal_year_id {fiscal_year_id}"
        )
    return float(res)


def calculate_percentage(numerator: float, denominator: float, precision: int = 2) -> str:
    """Return a formatted percentage string, e.g. "3.79%"."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage")
    pct = (numerator / denominator) * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)
