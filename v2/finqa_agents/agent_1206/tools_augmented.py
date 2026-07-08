import sqlite3
from functools import lru_cache
from typing import List

_DB_PATH = "synthetic_finance.db"  # produced by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------


def _get_ro_connection(db_path: str = _DB_PATH) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


@lru_cache(maxsize=None)
def _company_id(company: str, db_path: str = _DB_PATH) -> int:
    """Translate company name → surrogate ID (cached)."""
    company_lc = company.lower()
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id
              FROM companies
             WHERE lower(company_name) = ?
            """,
            (company_lc,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company: {company}")
        return row[0]


@lru_cache(maxsize=None)
def _year_id(year: int, db_path: str = _DB_PATH) -> int:
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year_id FROM calendar_years WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown calendar year: {year}")
        return row[0]


# ---------------------------------------------------------------------------
# Public tool functions (exposed to the agent)
# ---------------------------------------------------------------------------

def list_supported_companies(db_path: str = _DB_PATH) -> List[str]:
    """Return alphabetically-sorted company / segment names present in the DB."""
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_name FROM companies ORDER BY lower(company_name)")
        return [row[0] for row in cur.fetchall()]


def list_years_with_fx_data(company: str, category: str = "direct", db_path: str = _DB_PATH) -> List[int]:
    """List calendar years for which FX transaction data exists for <company, category>."""
    cid = _company_id(company, db_path)
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cy.year
              FROM fx_transaction_stats fs
              JOIN calendar_years cy ON cy.year_id = fs.year_id
             WHERE fs.company_id = ?
               AND lower(fs.category) = lower(?)
             ORDER BY cy.year
            """,
            (cid, category),
        )
        return [row[0] for row in cur.fetchall()]


def list_fx_categories(company: str, year: int, db_path: str = _DB_PATH) -> List[str]:
    """Return the set of FX categories recorded for <company, year>."""
    cid = _company_id(company, db_path)
    yid = _year_id(year, db_path)
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT category
              FROM fx_transaction_stats
             WHERE company_id = ? AND year_id = ?
            """,
            (cid, yid),
        )
        return [row[0] for row in cur.fetchall()]


def get_fx_amount(company: str, year: int, category: str = "direct", db_path: str = _DB_PATH) -> int:
    """Retrieve the FX gain (+) / loss (-) in millions for a specific category.

    Parameters
    ----------
    company : str
        Name of the entity (case-insensitive).
    year : int
        Calendar year.
    category : str, default "direct"
        One of the recorded FX categories (e.g., direct, derivative, hedge_error).

    Returns
    -------
    int
        Signed amount expressed in millions.
    """
    cid = _company_id(company, db_path)
    yid = _year_id(year, db_path)
    with _get_ro_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
              FROM fx_transaction_stats
             WHERE company_id = ? AND year_id = ? AND lower(category) = lower(?)
            """,
            (cid, yid, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No FX data found for company '{company}', year {year}, category '{category}'."
            )
        return row[0]


def sum_fx_amounts_by_category(company: str, year: int, categories: List[str], db_path: str = _DB_PATH) -> int:
    """Aggregate FX amounts across multiple categories for a given company/year."""
    return sum(get_fx_amount(company, year, cat, db_path) for cat in categories)


def compute_change(value_from: int, value_to: int) -> int:
    """Compute arithmetic change (value_to – value_from)."""
    return value_to - value_from
