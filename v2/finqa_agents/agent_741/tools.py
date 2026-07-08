import sqlite3
from functools import lru_cache

_DB_PATH = "synthetic_finance.db"  # Default location created by the db-generator.


def _get_connection():
    """Lightweight helper to open a read-only connection to the SQLite DB."""
    # Using URI mode so we can open as read-only which prevents accidental writes
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


@lru_cache(maxsize=None)
def _cached_commitments(year: int):
    """Internal helper that fetches the full commitment breakdown for a given year once and caches it."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT commitment_type, amount_millions
            FROM commitments
            WHERE year = ?;
            """,
            (year,),
        )
        rows = cur.fetchall()
    # Return as a dict {commitment_type: amount}
    return {ctype: amt for ctype, amt in rows}


# ---------- Public tool functions exposed to the agent ----------

def get_commitment_amount(year: int, commitment_type: str) -> float:
    """Return the dollar amount (in millions) of the specified commitment type for the given year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2015).
    commitment_type : str
        One of the commitment categories, e.g. "operating leases", "capital leases", etc.

    Returns
    -------
    float
        Monetary amount in millions of USD.
    """
    data = _cached_commitments(year)
    # Raise a clear error if commitment type not found so the agent can diagnose issues
    if commitment_type not in data:
        raise ValueError(f"Commitment type '{commitment_type}' not found for year {year}.")
    return data[commitment_type]


def get_total_commitments(year: int) -> float:
    """Return the total amount (in millions) of all commitments for the given year.

    The total is computed on the fly by summing all individual commitment categories
    recorded in the database for the provided fiscal year.
    """
    data = _cached_commitments(year)
    if not data:
        raise ValueError(f"No commitment data available for year {year}.")
    return sum(data.values())
