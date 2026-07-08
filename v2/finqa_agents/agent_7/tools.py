import sqlite3
from pathlib import Path
from typing import Union

# Default path where the synthetic_db_generator.py stores the DB
DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

#####################################################################
#                        Internal helpers                           #
#####################################################################

def _open_conn(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a read-only connection to the SQLite database."""
    return sqlite3.connect(str(db_path))


def _fetch_metric(metric_keyword: str, year: int, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> float:
    """Return the amount (in millions) for a metric identified by *metric_keyword* in *year*.

    The lookup is **case-insensitive** and searches for the *metric_keyword* as a
    substring of the *metric_name* column. If multiple rows match, the first one
    (by id) is returned.
    """
    conn = _open_conn(db_path)
    try:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM financial_metrics
            WHERE fiscal_year = ?
              AND LOWER(metric_name) LIKE '%' || LOWER(?) || '%'
            ORDER BY id ASC
            LIMIT 1;
            """,
            (year, metric_keyword),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric containing keyword '{metric_keyword}' for year {year} not found in DB {db_path}.")
        return float(row[0])
    finally:
        conn.close()

#####################################################################
#                               TOOLS                               #
#####################################################################

def get_net_earnings_amount(fiscal_year: int = 2019) -> float:
    """Return the *net earnings* amount (in millions) for the given fiscal year."""
    return _fetch_metric("net earnings", fiscal_year)


def get_operating_cash_flow_amount(fiscal_year: int = 2019) -> float:
    """Return the *net cash provided by operating activities* amount (in millions) for the given fiscal year."""
    return _fetch_metric("net cash provided by operating activities", fiscal_year)


def calculate_percentage(numerator: float, denominator: float, rounding: int = 1) -> str:
    """Return the percentage value of *numerator* divided by *denominator*.

    The returned string is rounded to *rounding* decimal places and suffixed with
    a percent sign, e.g. "63.6%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is zero.")
    pct = (numerator / denominator) * 100
    format_str = f"{{:.{rounding}f}}%"
    return format_str.format(pct)
