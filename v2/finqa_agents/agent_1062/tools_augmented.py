import sqlite3
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Path to the augmented database (created by synthetic_db_generator_augmented.py)
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _ensure_db() -> Path:
    if not DEFAULT_DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DEFAULT_DB_PATH}. Did you run synthetic_db_generator_augmented.py ?"
        )
    return DEFAULT_DB_PATH


def _get_statement_id(conn: sqlite3.Connection, company: str, year: int, stmt_type: str = "balance_sheet") -> int:
    cur = conn.execute(
        """
        SELECT fs.id
        FROM financial_statements AS fs
        JOIN companies AS c ON c.id = fs.company_id
        WHERE c.name = ?
          AND fs.fiscal_year = ?
          AND fs.statement_type = ?
        LIMIT 1;
        """,
        (company, year, stmt_type),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No {stmt_type} found for company '{company}' in year {year}.")
    return int(row[0])


def _query_line_item(company: str, year: int, metric_key: str, stmt_type: str = "balance_sheet") -> float:
    db_path = _ensure_db()
    with sqlite3.connect(db_path) as conn:
        stmt_id = _get_statement_id(conn, company, year, stmt_type)
        cur = conn.execute(
            """
            SELECT amount
            FROM line_items
            WHERE statement_id = ? AND metric_key = ?
            LIMIT 1;
            """,
            (stmt_id, metric_key),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Metric '{metric_key}' not found for {company} {year} ({stmt_type})."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the list of company names present in the database."""
    db_path = _ensure_db()
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def fetch_balance_sheet_line_item(company: str, year: int, metric_key: str) -> float:
    """Retrieve a specific balance-sheet line item (in millions USD).

    Example metric keys include: 'short_term_debt', 'long_term_debt',
    'cash_equivalents', 'marketable_securities', etc.
    """
    return _query_line_item(company, year, metric_key, stmt_type="balance_sheet")


def compute_total_debt(short_term_debt: float, long_term_debt: float) -> float:
    """Combine short-term and long-term debt to obtain TOTAL debt."""
    return short_term_debt + long_term_debt


def compute_liquid_assets(cash_equivalents: float, marketable_securities: float) -> float:
    """Combine cash equivalents and marketable securities to obtain total liquid assets."""
    return cash_equivalents + marketable_securities


def calculate_ratio(numerator: float, denominator: float, decimal_places: int = 2) -> float:
    """Return (numerator / denominator) rounded to a desired number of decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    ratio = numerator / denominator
    rounded = Decimal(ratio).quantize(
        Decimal("1." + "0" * decimal_places), rounding=ROUND_HALF_UP
    )
    return float(rounded)

# ----------------- Supplementary/decoy tools ----------------- #

def fetch_income_statement_line_item(company: str, year: int, metric_key: str) -> Optional[float]:
    """(Decoy) Retrieve a value from the income statement, if it exists.
    Returns None when the metric is absent. Not needed for the primary task.
    """
    try:
        return _query_line_item(company, year, metric_key, stmt_type="income_statement")
    except ValueError:
        return None


def compute_sum(values: List[float]) -> float:
    """Utility that simply returns the sum of a list of numbers."""
    return sum(values)
