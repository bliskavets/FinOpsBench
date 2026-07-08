import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Optional

"""
tools_augmented.py
------------------
A richer set of abstractions built on top of the *augmented* synthetic
financial database.  They are purposely granular so that an agent must chain
several of them to reach the final answer.

IMPORTANT:  No direct SQL access is exposed – every helper is a narrowly
scoped, human-readable function that returns just enough information for the
question at hand while allowing plenty of room for distraction / error.
"""

###############################################################################
# Internal helpers                                                             #
###############################################################################
_DB_PATH = Path("synthetic_finance.db")


def _ro_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode and return the connection."""
    if db_path is None:
        db_path = _DB_PATH
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


###############################################################################
# Simple data-access tools                                                    #
###############################################################################

def get_company_total_mw(company_name: str, year: int = 2008) -> float:
    """Return the **owned & leased capability (MW)** for a given company/year."""
    query = (
        "SELECT total_mw FROM company_totals ct "
        "JOIN companies c ON c.id = ct.company_id "
        "WHERE LOWER(c.name) = LOWER(?) AND ct.year = ?"
    )
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No capability figure for company '{company_name}' in {year}."
            )
        return float(row[0])


def list_company_totals(year: int = 2008, include_aggregate: bool = False) -> List[Tuple[str, float]]:
    """Return (company_name, total_mw) for *all* companies having data that year.

    Parameters
    ----------
    year : int
        Fiscal year to inspect (default 2008).
    include_aggregate : bool, optional
        If ``True`` include the special pseudo-company called "total" that
        stores the system-wide aggregate published in the disclosure.  Agents
        are expected to set this flag to *False* and re-compute the total by
        summing individual companies – an extra reasoning hop.
    """
    query = (
        "SELECT c.name, ct.total_mw FROM company_totals ct "
        "JOIN companies c ON c.id = ct.company_id "
        "WHERE ct.year = ?"
    )
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        records = [(name, float(tot)) for name, tot in cur.fetchall()]

    if not include_aggregate:
        records = [(n, t) for n, t in records if n.lower().strip() != "total"]
    return records


def get_company_energy_breakdown(company_name: str, year: int = 2008) -> Dict[str, float]:
    """Return capability broken down by energy source for the given company/year.
    This helper is *not* required for the answer but may distract an agent.
    """
    sql = (
        "SELECT es.code, cbs.capability_mw FROM capability_by_source cbs "
        "JOIN companies c ON c.id = cbs.company_id "
        "JOIN energy_sources es ON es.id = cbs.source_id "
        "WHERE LOWER(c.name) = LOWER(?) AND cbs.year = ?"
    )
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, (company_name, year))
        return {code: float(mw) for code, mw in cur.fetchall()}

###############################################################################
# Light-weight numeric helpers                                                #
###############################################################################

def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of a list of floats (no rounding applied)."""
    return float(sum(values))


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Compute ``part / whole * 100`` and round to the requested decimals."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0")
    return round(part / whole * 100.0, decimals)


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Return a *string* like "26.5%" using the specified number of decimals."""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)

###############################################################################
# __all__ – so that agent frameworks can introspect for tool auto-registration
###############################################################################
__all__ = [
    # Data access
    "get_company_total_mw",
    "list_company_totals",
    "get_company_energy_breakdown",
    # Maths helpers
    "sum_numbers",
    "calculate_percentage",
    "format_as_percentage",
]
