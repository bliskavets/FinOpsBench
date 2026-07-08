import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _open_connection():
    """Helper that returns a sqlite3 connection to the synthetic finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Make sure synthetic_db_generator.py was executed first."
        )
    return sqlite3.connect(DB_PATH)


def get_benefit_payment(label: str) -> float:
    """
    Return the anticipated benefit payment (in millions) for the given label.

    The label can be a single year such as "2015" or a multi-year period label
    such as "2016-2020".
    """
    with _open_connection() as conn:
        cursor = conn.execute(
            "SELECT amount_millions FROM benefit_payments WHERE year = ?", (label,)
        )
        row = cursor.fetchone()
        if not row:
            raise ValueError(f"No benefit payment information found for label '{label}'.")
        return float(row[0])


def list_available_benefit_labels():
    """
    Return a list with all year / period labels that have anticipated benefit
    payment information in the database.
    """
    with _open_connection() as conn:
        cursor = conn.execute("SELECT year FROM benefit_payments ORDER BY year")
        return [row[0] for row in cursor.fetchall()]  # type: ignore
