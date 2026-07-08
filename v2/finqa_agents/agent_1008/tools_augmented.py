import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
------------------------------------------------------------------------------
 tools_augmented.py
------------------------------------------------------------------------------
High-level, human-readable helper functions that wrap the *augmented* SQLite
schema created by ``synthetic_db_generator_augmented.py``.  The intent is to
present an API surface that feels realistic and that entices an agent into
exploring dead-ends while still providing a clear (multi-hop) route to the
information necessary for the target analytic task.

IMPORTANT – *No* caller is allowed to speak raw SQL.  All database interaction
MUST flow through these abstractions.  Each tool therefore constitutes a
separate "hop" in the reasoning chain available to an agent.
------------------------------------------------------------------------------
Schema recap (only the parts that matter to these helpers):

    sbc_quarterly
        year        INTEGER
        quarter     INTEGER  (1-4)
        tax_status  TEXT     ("net" | "pre")
        amount      REAL     (millions USD)
        PRIMARY KEY (year, quarter, tax_status)

    headcount_by_function          -- decoy
    rnd_spend_quarterly            -- decoy
    daily_stock_price              -- decoy
------------------------------------------------------------------------------
"""

# Default location of the DB file that the generator writes
_DEFAULT_DB = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal utility – open a **read-only** SQLite connection so tools cannot
# accidentally mutate data.
# ---------------------------------------------------------------------------

def _ro_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    db = db_path or _DEFAULT_DB
    if not db.exists():
        raise FileNotFoundError(
            f"Database not found at {db.resolve()}.  Did you run the generator?"
        )
    uri = f"file:{db.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#  TOOL 1
# ---------------------------------------------------------------------------

def get_quarterly_share_based_compensation(
    year: int, quarter: int, *, tax_status: str = "net", db_path: Optional[Path] = None
) -> float:
    """Return share-based compensation *for a single quarter*.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2012).
    quarter : int
        Quarter 1-4.
    tax_status : {"net", "pre"}
        Whether to fetch net-of-tax or pre-tax figures.
    db_path : pathlib.Path, optional
        Custom path to the SQLite file.

    Returns
    -------
    float
        Amount in **millions of USD**.
    """
    if tax_status not in {"net", "pre"}:
        raise ValueError("tax_status must be either 'net' or 'pre'.")

    sql = """
        SELECT amount
        FROM   sbc_quarterly
        WHERE  year = ? AND quarter = ? AND tax_status = ?;
    """
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (year, quarter, tax_status))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No SBC data for Y{year} Q{quarter} tax-status '{tax_status}'."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
#  TOOL 2
# ---------------------------------------------------------------------------

def list_quarters_with_sbc(
    year: int, *, tax_status: str = "net", db_path: Optional[Path] = None
) -> List[Tuple[int, float]]:
    """Return *all* quarters with their amounts for the given year.

    The result is a list ``[(quarter, amount), …]`` sorted by quarter number.
    """
    if tax_status not in {"net", "pre"}:
        raise ValueError("tax_status must be 'net' or 'pre'.")

    sql = """
        SELECT quarter, amount
        FROM   sbc_quarterly
        WHERE  year = ? AND tax_status = ?
        ORDER  BY quarter ASC;
    """
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (year, tax_status))
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"No SBC rows found for year {year}.")
        return [(int(q), float(a)) for q, a in rows]


# ---------------------------------------------------------------------------
#  TOOL 3  (convenience – still keeps at least two hops overall)
# ---------------------------------------------------------------------------

def get_annual_share_based_compensation(
    year: int, *, tax_status: str = "net", db_path: Optional[Path] = None
) -> float:
    """Aggregate quarterly rows to an *annual* total.

    A deliberate agent *could* call ``list_quarters_with_sbc`` and sum the
    amounts itself; this helper simply hides that SQL aggregation yet still
    obliges the agent to call it separately for each year before computing
    growth rates.
    """
    if tax_status not in {"net", "pre"}:
        raise ValueError("tax_status must be 'net' or 'pre'.")

    sql = """
        SELECT SUM(amount)
        FROM   sbc_quarterly
        WHERE  year = ? AND tax_status = ?;
    """
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (year, tax_status))
        total, = cur.fetchone()
        if total is None:
            raise ValueError(f"Could not compute annual SBC for {year}.")
        return float(total)


# ---------------------------------------------------------------------------
#  TOOLs 4-6 – Decoys --------------------------------------------------------
# ---------------------------------------------------------------------------

def get_headcount(year: int, function: str, db_path: Optional[Path] = None) -> int:
    """Return the employee count for *function* in *year*.  (Decoy.)"""
    sql = """SELECT employees FROM headcount_by_function WHERE year=? AND function=?;"""
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (year, function))
        row = cur.fetchone()
        if row is None:
            raise ValueError("No headcount data found.")
        return int(row[0])


def get_rnd_spend(year: int, quarter: int, db_path: Optional[Path] = None) -> float:
    """Return R&D spend for a given quarter.  (Decoy.)"""
    sql = """SELECT spend FROM rnd_spend_quarterly WHERE year=? AND quarter=?;"""
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (year, quarter))
        row = cur.fetchone()
        if row is None:
            raise ValueError("No R&D spend data found.")
        return float(row[0])


def get_stock_price(date_iso: str, db_path: Optional[Path] = None) -> Tuple[float, float]:
    """Return (open, close) price for *date_iso*.  (Heavy decoy.)"""
    sql = """SELECT open, close FROM daily_stock_price WHERE trade_date=?;"""
    with _ro_conn(db_path) as conn:
        cur = conn.execute(sql, (date_iso,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("No price data for that date.")
        return float(row[0]), float(row[1])


# ---------------------------------------------------------------------------
# __all__ makes the public surface explicit (handy when the agent introspects)
# ---------------------------------------------------------------------------
__all__ = [
    "get_quarterly_share_based_compensation",
    "list_quarters_with_sbc",
    "get_annual_share_based_compensation",
    "get_headcount",
    "get_rnd_spend",
    "get_stock_price",
]
