import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to open a read-only connection to the SQLite DB."""
    # If the user passes a custom path, use it, otherwise fall back to default.
    path = db_path or _DB_PATH
    # `uri=True` lets us open the file in read-only mode (safer).
    # If the file does not exist an exception will raise – that is okay.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ----------------------- public tools ----------------------- #

def get_pre_tax_catastrophe_loss(year: int, db_path: Optional[str] = None) -> float:  # noqa: D401
    """Return the company’s pre-tax catastrophe loss (in USD millions) for the given calendar year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2014).
    db_path : str, optional
        Custom path to the SQLite database.  If omitted, the default
        `synthetic_finance.db` is used.

    Returns
    -------
    float
        The pre-tax catastrophe loss for the specified year.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pre_tax_loss FROM catastrophe_losses WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No catastrophe-loss record found for year {year}.")
        return float(row[0])


def compute_ratio(numerator_value: float, denominator_value: float, precision: int = 2) -> float:  # noqa: D401,E501
    """Return the ratio `numerator_value / denominator_value` rounded to *precision* decimals.

    This is a light-weight helper so that an agent can combine individual numeric
    look-ups into a derived answer without doing the arithmetic internally.
    """
    if denominator_value == 0:
        raise ZeroDivisionError("Denominator provided to compute_ratio is zero.")
    ratio = numerator_value / denominator_value
    return round(ratio, precision)


__all__ = [
    "get_pre_tax_catastrophe_loss",
    "compute_ratio",
]