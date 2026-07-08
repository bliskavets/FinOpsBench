import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"

# -----------------------  Low-level helpers  -----------------------

def _get_connection():
    """Internal helper that returns a read-only connection to the sqlite DB."""
    # URI mode with immutable=1 opens the db read-only which is faster and safer.
    return sqlite3.connect(f"file:{DB_PATH}?immutable=1", uri=True)

# -----------------------  Public tools  ----------------------------

def list_all_utilities() -> List[str]:
    """Return a list with the names of all utility/operating companies present in the data set."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT company FROM generation_capability ORDER BY company ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_company_generation_capacity(company_name: str) -> int:
    """Return the owned & leased dependable generation capability (in MW) for the given company.
    Raises:
        ValueError: If the company is not found in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_capacity_mw FROM generation_capability WHERE company = ?;",
            (company_name.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in the database.")
    return row[0]


def sum_generation_capacity(companies: List[str]) -> int:
    """Return the sum of generation capability (in MW) for the provided list of companies.
    The function ignores company names that are not found.
    """
    if not companies:
        return 0
    placeholders = ",".join(["?"] * len(companies))
    query = f"SELECT SUM(total_capacity_mw) FROM generation_capability WHERE company IN ({placeholders});"
    with _get_connection() as conn:
        cur = conn.execute(query, [c.lower() for c in companies])
        (total,) = cur.fetchone()
    return total or 0

# Explicit export list so that the agent loader knows what to expose
__all__ = [
    "list_all_utilities",
    "get_company_generation_capacity",
    "sum_generation_capacity",
]