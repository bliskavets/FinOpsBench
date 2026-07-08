import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Path to the SQLite database.  The evaluation harness will always generate
# the database in the working directory under this exact file name.
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Tool 1: Retrieve all controversy ranges currently stored in the database
# ---------------------------------------------------------------------------

def get_all_controversy_ranges() -> List[Tuple[int, int]]:
    """Return a list of (start_year, end_year) tuples.

    Each tuple represents an inclusive range of tax years that are under
    controversy according to the company’s disclosure.  The underlying data
    live in the table `controversy_ranges` that was created by
    `synthetic_db_generator.py`.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT start_year, end_year FROM controversy_ranges")
    ranges = cursor.fetchall()  # List[Tuple[int, int]]

    conn.close()
    return ranges


# ---------------------------------------------------------------------------
# Tool 2: Expand an inclusive year range into the list of individual years
# ---------------------------------------------------------------------------

def expand_year_range(start_year: int, end_year: int) -> List[int]:
    """Return a list of individual years between start_year and end_year.

    The function automatically makes the range direction-agnostic: if the
    caller accidentally passes (end_year, start_year), the function will
    correct the order before generating the list.
    """
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    return list(range(start_year, end_year + 1))
