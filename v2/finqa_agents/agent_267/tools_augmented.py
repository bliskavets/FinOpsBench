import sqlite3
from pathlib import Path
from typing import Dict, List

# Path where the augmented database is expected to live after running
# `synthetic_db_generator_augmented.py`.
DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a read-only sqlite connection to the finance database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOLS – every public function below is automatically considered a tool that
# an agent can invoke by name.  Each one contains a concise description in the
# docstring so that an LLM can understand its purpose.
# ---------------------------------------------------------------------------

def list_all_units() -> List[str]:
    """Return every strategic-merchandise unit name available in the DB (unordered)."""
    with _get_ro_connection() as con:
        rows = con.execute(
            "SELECT unit_name FROM strategic_merchandise_unit"
        ).fetchall()
    return [r[0] for r in rows]


def find_unit_id(unit_name: str) -> int:
    """Translate a human-readable strategic unit name into its internal numeric ID."""
    with _get_ro_connection() as con:
        row = con.execute(
            "SELECT unit_id FROM strategic_merchandise_unit WHERE LOWER(unit_name)=LOWER(?)",
            (unit_name,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown strategic unit: {unit_name}")
    return int(row[0])


def get_fiscal_year_id(year: int) -> int:
    """Return the internal primary-key ID for a given 4-digit fiscal year."""
    with _get_ro_connection() as con:
        row = con.execute(
            "SELECT year_id FROM fiscal_year WHERE year=?",
            (year,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} not present in DB")
    return int(row[0])


def get_percentage_by_unit_id(unit_id: int, fiscal_year: int) -> float:
    """Retrieve the net-sales percentage for *unit_id* in *fiscal_year*."""
    fy_id = get_fiscal_year_id(fiscal_year)
    with _get_ro_connection() as con:
        row = con.execute(
            """
            SELECT percentage
            FROM unit_sales_percentage
            WHERE unit_id=? AND year_id=?
            """,
            (unit_id, fy_id),
        ).fetchone()
    if row is None:
        raise ValueError(
            f"No percentage stored for unit_id={unit_id} in FY {fiscal_year}"
        )
    return float(row[0])


def compute_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator/denominator* as float; raises ZeroDivisionError when appropriate."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing ratio")
    return numerator / denominator


def get_channel_breakdown(unit_name: str, fiscal_year: int) -> Dict[str, float]:
    """Return the in-store and online percentages for *unit_name* in *fiscal_year* (decoy data)."""
    unit_id = find_unit_id(unit_name)
    fy_id = get_fiscal_year_id(fiscal_year)
    with _get_ro_connection() as con:
        rows = con.execute(
            """
            SELECT sc.channel_name, ucp.percentage
            FROM unit_sales_channel_pct AS ucp
              JOIN sales_channel sc USING(channel_id)
            WHERE ucp.unit_id=? AND ucp.year_id=?
            """,
            (unit_id, fy_id),
        ).fetchall()
    return {channel: pct for channel, pct in rows}


def get_total_percentage_for_year(fiscal_year: int) -> float:
    """Sum of all unit percentages for the supplied fiscal year (sanity / decoy)."""
    fy_id = get_fiscal_year_id(fiscal_year)
    with _get_ro_connection() as con:
        row = con.execute(
            "SELECT SUM(percentage) FROM unit_sales_percentage WHERE year_id=?",
            (fy_id,),
        ).fetchone()
    return float(row[0] if row[0] is not None else 0.0)
