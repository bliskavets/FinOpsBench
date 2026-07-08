import sqlite3
from pathlib import Path
from typing import Optional

DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool): run a single-value SELECT.
# ---------------------------------------------------------------------------

def _fetch_amount(category_name: str, year: int) -> Optional[float]:
    """Return the amount_mm for the given *category_name* and *year*.

    If the pair is not found, ``None`` is returned. The helper assumes the
    SQLite database created by *synthetic_db_generator.py* is located in the
    current working directory (or the path specified by *DB_NAME*)."""

    db_path = Path(DB_NAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{DB_NAME}' not found. Run synthetic_db_generator.py first."
        )

    con = sqlite3.connect(str(db_path))
    cur = con.cursor()
    cur.execute(
        """
        SELECT amount_mm
          FROM cash_flows
         WHERE year = ? AND lower(category) = lower(?)
        """,
        (year, category_name),
    )
    row = cur.fetchone()
    con.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_operating_cash(year: int) -> float:
    """Return the net cash *provided by operating activities* for the given *year* (in millions).

    Example usage:
        >>> get_operating_cash(2019)
        2310.2
    """
    category = "net cash provided by operating activities"
    result = _fetch_amount(category, year)
    if result is None:
        raise ValueError(f"No operating-activities cash flow found for year {year}.")
    return result


def get_investing_cash(year: int) -> float:
    """Return the net cash *used for investing activities* for the given *year* (in millions).

    The amount is typically negative because investing activities consume cash.
    """
    category = "net cash used for investing activities"
    result = _fetch_amount(category, year)
    if result is None:
        raise ValueError(f"No investing-activities cash flow found for year {year}.")
    return result


def get_financing_cash(year: int) -> float:
    """Return the net cash *provided by (used for) financing activities* for the given *year* (in millions)."""
    category = "net cash provided by ( used for ) financing activities"
    result = _fetch_amount(category, year)
    if result is None:
        raise ValueError(f"No financing-activities cash flow found for year {year}.")
    return result