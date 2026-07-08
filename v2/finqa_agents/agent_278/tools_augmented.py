import os
import sqlite3
from typing import List, Optional

DB_PATH_DEFAULT = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper to obtain a *read-only* sqlite connection
# ---------------------------------------------------------------------------

def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    if db_path is None:
        db_path = DB_PATH_DEFAULT
    # open in read-only mode so that an agent cannot accidentally mutate data
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core tools that, when composed, allow an agent to answer the question.
# Each tool is intentionally low-level so that the correct trajectory requires
# several hops rather than a single call.
# ---------------------------------------------------------------------------

def get_countries_with_data_for_year(year: int, db_path: Optional[str] = None) -> List[str]:
    """Return a list of country names that have cross-border data for *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2006).
    db_path : str, optional
        SQLite database file to query. Defaults to the environment variable
        SYNTHETIC_FINANCE_DB or "synthetic_finance.db".
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name
            FROM cross_border_outstandings AS x
            JOIN countries AS c ON c.id = x.country_id
            WHERE x.year = ?
            ORDER BY c.name COLLATE NOCASE;
            """,
            (year,),
        )
        return [row[0] for row in cur.fetchall()]


def get_cross_border_amount(country: str, year: int, db_path: Optional[str] = None) -> float:
    """Return cross-border outstanding amount (in millions) for *country* in *year*."""
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT x.amount_millions
            FROM cross_border_outstandings AS x
            JOIN countries AS c ON c.id = x.country_id
            WHERE c.name = ? AND x.year = ?;
            """,
            (country.lower(), year),  # country names are stored in lowercase
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No cross-border data for {country!r} in {year}.")
        return float(row[0])


def get_kpi_value(year: int, category: str, name: str, db_path: Optional[str] = None) -> float:
    """Generic accessor for the *financial_kpis* table.

    This function can be used, for instance, to retrieve the percentage that
    cross-border outstandings represent of total assets:

        pct = get_kpi_value(2006, "cross_border", "pct_of_total_assets")
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM financial_kpis WHERE year = ? AND category = ? AND name = ?;",
            (year, category, name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No KPI called '{name}' for category '{category}' in {year}.")
        return float(row[0])


def compute_total_consolidated_assets(cross_border_millions: float, percentage_of_total: float) -> float:
    """Given cross-border amount and its share (%), compute total consolidated assets."""
    if percentage_of_total == 0:
        raise ValueError("Percentage_of_total must be non-zero.")
    return cross_border_millions / (percentage_of_total / 100.0)


# ---------------------------------------------------------------------------
# Additional/decoy utilities – useful for exploration but not necessary for
# the focal question. They increase surface area and potential distractions.
# ---------------------------------------------------------------------------

def list_available_years(db_path: Optional[str] = None) -> List[int]:
    """Return sorted list of years for which *any* KPI is recorded."""
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM financial_kpis UNION SELECT DISTINCT year FROM cross_border_outstandings;")
        return sorted({row[0] for row in cur.fetchall()})


def get_tier1_ratio(year: int, db_path: Optional[str] = None) -> float:
    """Return Tier-1 capital ratio for *year* (irrelevant to the main task)."""
    return get_kpi_value(year, "capital", "tier1_ratio", db_path)
