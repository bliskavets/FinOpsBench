import sqlite3
from typing import Optional
from pathlib import Path

# ---------------------------------------------------------------------------
# Tools for interacting with the synthetic finance database (BASE version)
# ---------------------------------------------------------------------------
# Each tool is a thin, human-readable abstraction above the underlying SQLite
# database.  They are intentionally low-level enough that several calls are
# required to answer the question, forcing a multi-hop reasoning chain.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    if db_path is None:
        db_path = _DB_PATH
    # URI with immutable flag = 1 to make it read-only
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


# ---------------------------  DATA RETRIEVAL TOOLS  ---------------------------

def get_company_total_capability(company_name: str) -> float:
    """
    Return the *owned and leased* capability (MW) for the specified company.

    Parameters
    ----------
    company_name : str
        Exact company name to query (case-insensitive).

    Returns
    -------
    float
        Capability value in MW.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_mw FROM company_capabilities
            WHERE LOWER(company_name) = LOWER(?)
            """,
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in database")
        return float(row[0])


def get_entergy_system_total_capability() -> float:
    """
    Return the overall *total* owned and leased capability (MW) for the entire
    Entergy system.
    """
    # The row with company_name = 'total' stores the aggregate value.
    return get_company_total_capability("total")


# ---------------------------  CALCULATION TOOLS  -----------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """
    Compute the percentage that `part` represents out of `whole`.

    The result is rounded to the specified number of decimal places (default 1)
    to match the formatting style seen in the disclosure.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator=0")
    percentage = part / whole * 100.0
    return round(percentage, decimals)
