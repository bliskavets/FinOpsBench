import sqlite3
from typing import List, Union

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (kept private – not exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a read-only connection to the synthetic DB (creates if missing)."""
    # URI mode forces read-only so that agent can not mutate the DB accidentally.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_years_for_asset(asset_type: str) -> List[int]:
    """
    Return a sorted list of fiscal years for which *asset_type* appears in the
    securitised assets database.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT fiscal_year FROM securitized_assets WHERE asset_type = ? ORDER BY fiscal_year ASC",
        (asset_type.lower(),),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_asset_amount_in_millions(asset_type: str, fiscal_year: int) -> int:
    """
    For the given asset_type and fiscal_year return the securitised amount
    (in millions).  If the pair does not exist an error is raised.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_mn FROM securitized_assets WHERE asset_type = ? AND fiscal_year = ?",
        (asset_type.lower(), fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for {asset_type!r} in fiscal year {fiscal_year}")
    return row[0]


def add_numbers(numbers: Union[List[Union[int, float]], tuple]) -> Union[int, float]:
    """
    Return the arithmetic sum of *numbers* (which must be a list/tuple of
    ints/floats).  Provided as a generic calculator utility.
    """
    if not isinstance(numbers, (list, tuple)):
        raise TypeError("numbers must be a list or tuple of numeric values")
    total = 0
    for n in numbers:
        if not isinstance(n, (int, float)):
            raise TypeError("all elements of numbers must be numeric")
        total += n
    return total
