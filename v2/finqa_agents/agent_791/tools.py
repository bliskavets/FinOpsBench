import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH_DEFAULT = Path("synthetic_finance.db")


def _fetch_amount(item_key: str, as_of_date: str, db_path: Optional[Path] = None) -> float:
    """Internal helper that queries the SQLite DB and returns the amount (in millions) for a given
    accounting item and date.
    """
    db_to_use = db_path or _DB_PATH_DEFAULT
    if not db_to_use.exists():
        raise FileNotFoundError(
            f"Database file '{db_to_use}' was not found. Have you run the DB generator?"
        )

    with sqlite3.connect(db_to_use) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM   tax_figures
            WHERE  item = ? AND as_of_date = ?
            """,
            (item_key, as_of_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No record found for item '{item_key}' on date '{as_of_date}' in table 'tax_figures'"
            )
        return float(row[0])


def get_unrecognized_tax_benefits(as_of_date: str, db_path: Optional[Path] = None) -> float:
    """Return the total unrecognized tax benefits (in millions of USD) for the specified date."""
    return _fetch_amount("unrecognized_tax_benefits", as_of_date, db_path=db_path)


def get_interest_and_penalties_liability(as_of_date: str, db_path: Optional[Path] = None) -> float:
    """Return the liability for interest and penalties related to unrecognized tax benefits
    (in millions of USD) for the specified date.
    """
    return _fetch_amount("interest_and_penalties_liability", as_of_date, db_path=db_path)
