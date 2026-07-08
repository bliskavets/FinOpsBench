import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Tooling layer (v1 – minimal but multi-hop capable)
# ---------------------------------------------------------------------------
# The tools hide the raw SQL layer from an LLM-based agent.  Each helper
# exposes a single, well-scoped business-level fact about the discontinued
# glass segment that may be combined with others to solve analytical tasks.
# ---------------------------------------------------------------------------

# NOTE:  The database path can be overridden by setting the environment
#        variable `SYNTHETIC_FINANCE_DB_PATH`.  If it is not provided we fall
#        back to the default file name used by the generator scripts.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


# --- Internal helper --------------------------------------------------------

def _fetch_single_value(column: str, year: int) -> Optional[float]:
    """Low-level helper that fetches *one* numeric cell from the finance table.

    Parameters
    ----------
    column : str
        The column name we want to retrieve.
    year : int
        Fiscal year that acts as the primary key.

    Returns
    -------
    Optional[float]
        The value found in the database or ``None`` if the record/column is
        absent.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        f"SELECT {column} FROM glass_segment_financials WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None
    return row[0]


# --- Public tools -----------------------------------------------------------

def get_glass_segment_net_sales(year: int) -> Optional[float]:
    """Return *net sales* (in millions of USD) for the glass segment in `year`."""
    return _fetch_single_value("net_sales", year)


def get_glass_segment_income_from_operations(year: int) -> Optional[float]:
    """Return *income from operations* (in millions of USD) for the glass segment in `year`."""
    return _fetch_single_value("income_from_operations", year)


def list_available_glass_segment_years() -> List[int]:
    """Return the list of fiscal years for which glass-segment data exists."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM glass_segment_financials ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


# ---------------------------------------------------------------------------
# These are the *only* objects that will be exported when an LLM agent imports
# `tools`.  Everything else (internal helpers, globals) remains private.
# ---------------------------------------------------------------------------
__all__ = [
    "get_glass_segment_net_sales",
    "get_glass_segment_income_from_operations",
    "list_available_glass_segment_years",
]
