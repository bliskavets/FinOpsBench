import sqlite3
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

# Default location of the sqlite DB that synthetic_db_generator.py creates.
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _query_single_value(year: int, metric: str, db_path: Path = DEFAULT_DB_PATH) -> float:
    """Internal helper that fetches a single numeric value for (year, metric).

    Parameters
    ----------
    year : int
        The fiscal year requested (e.g. 2007).
    metric : str
        The metric key as it is stored in the database (e.g. "total_debt").
    db_path : Path
        Path to the sqlite database file.  Defaults to synthetic_finance.db located
        next to this tools file.

    Returns
    -------
    float
        The amount stored in the DB for the given year & metric.
    """
    if not db_path.exists():
        raise FileNotFoundError(
            f"Could not find database at {db_path}. Make sure synthetic_db_generator.py has been run."
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM financial_metrics
            WHERE year = ? AND metric = ?
            LIMIT 1;
            """,
            (year, metric),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No record found for metric '{metric}' in year {year}.")
    return float(row[0])


# ----------------- Public tools exposed to the agent ----------------- #

def fetch_total_debt_figure(year: int) -> float:
    """Return the company’s total debt (in millions) for the specified year."""
    return _query_single_value(year, "total_debt")


def fetch_cash_and_equivalents_figure(year: int) -> float:
    """Return the company’s cash, cash equivalents and marketable securities (in millions) for the specified year."""
    return _query_single_value(year, "cash_cash_equivalents_and_marketable_securities")


def calculate_ratio(numerator: float, denominator: float, decimal_places: int = 2) -> float:
    """Compute a rounded ratio (numerator / denominator).

    Parameters
    ----------
    numerator : float
        The value that will appear in the numerator of the ratio.
    denominator : float
        The value that will appear in the denominator of the ratio.
    decimal_places : int, optional
        Number of digits after the decimal point to round to. Defaults to 2.

    Returns
    -------
    float
        The rounded ratio.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    ratio = numerator / denominator
    rounded = Decimal(ratio).quantize(Decimal("1." + "0" * decimal_places), rounding=ROUND_HALF_UP)
    return float(rounded)
