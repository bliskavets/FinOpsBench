import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH} was not found. Run synthetic_db_generator.py first."
        )


def get_sponsorship_amount_for_year(year_label: str) -> int:
    """Return the minimum sponsorship/marketing payment (in whole dollars) scheduled for the
    specified year label (e.g. "2018", "2020", or "2022 and thereafter").

    The function looks up the value in the internal finance database and returns it
    as an integer number of dollars.
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM sponsorship_schedule WHERE year_label = ?",
            (year_label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No sponsorship data found for year label: {year_label}")
        return row[0]


def get_total_future_minimum_sponsorship_payments() -> int:
    """Return the total future minimum sponsorship and other payments (in whole dollars).

    This corresponds to the row labeled "total future minimum sponsorship and other payments"
    in the underlying data source.
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM sponsorship_schedule WHERE year_label = ?",
            ("total future minimum sponsorship and other payments",),
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Total sponsorship payments row was not found in the database.")
        return row[0]
