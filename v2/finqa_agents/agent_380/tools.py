import sqlite3
from functools import lru_cache

# ---------------------------------------------------------------------------
# Internal helper – keeps the path to the SQLite DB used by all tools.
# The DB is created by `synthetic_db_generator.py` and lives in the project
# root with this fixed name.  If somebody wants a different location they can
# simply monkey-patch `DB_PATH` before calling the tools.
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level accessor (memoised so we keep at most one open connection).
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached read-only connection to the synthetic finance DB."""
    # `uri=True` allows us to open the DB in read-only mode so tools cannot
    # accidentally mutate it.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public Tool 1 – generic value fetcher.
# ---------------------------------------------------------------------------

def get_asbestos_stat(year: int, metric: str) -> int:
    """
    Retrieve a single numeric value from the asbestos_case_stats table.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2010).
    metric : str
        One of the metric names stored in the DB, such as
        "new_cases_filed" or "total_cases".

    Returns
    -------
    int
        The value stored in the database for (year, metric).

    Raises
    ------
    KeyError
        If the (year, metric) pair is not present in the database.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM   asbestos_case_stats
        WHERE  year = ?
        AND    metric = ?
        """,
        (year, metric),
    )
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"No entry for year={year}, metric='{metric}' in DB")
    return row[0]

# ---------------------------------------------------------------------------
# Public Tool 2 – specialised helper for readability (uses Tool 1 internally).
# ---------------------------------------------------------------------------

def get_new_asbestos_cases_filed(year: int) -> int:
    """
    Get the number of new asbestos cases filed in the specified year.
    """
    return get_asbestos_stat(year, "new_cases_filed")

# ---------------------------------------------------------------------------
# Public Tool 3 – another specialised helper for total cases at year end.
# ---------------------------------------------------------------------------

def get_total_asbestos_cases(year: int) -> int:
    """
    Get the total number of asbestos cases outstanding as of 31 December
    of the specified year.
    """
    return get_asbestos_stat(year, "total_cases")

__all__ = [
    "get_asbestos_stat",
    "get_new_asbestos_cases_filed",
    "get_total_asbestos_cases",
]