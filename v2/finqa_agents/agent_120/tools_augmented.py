import sqlite3
import re
from pathlib import Path

"""
This module exposes a *richer* set of tools than the minimal tools.py version.
The goal is to force an agent to perform multiple hops (and possibly stumble on
some rabbit-holes) before it can reach the information required to calculate
PCA’s 2002 operating margin.

Database schema (see synthetic_db_generator_augmented.py):
    companies(id, ticker, name)
    financial_facts(company_id, year, fact, value)

Only two facts – "net_sales" and "ebit" – are ultimately needed, but many more
facts and helper utilities are provided to expand the action space.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _ensure_db_available():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database file at {DB_PATH} – did you run the db generator?"
        )


def _fetchall(query: str, params: tuple = ()):  # returns list[tuple]
    _ensure_db_available()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()):  # returns tuple | None
    rows = _fetchall(query, params)
    if not rows:
        return None
    return rows[0]

# ---------------------------------------------------------------------------
# TOOL FUNCTIONS – these are what the agent will have access to.
# ---------------------------------------------------------------------------

def list_all_companies():
    """Return a list of dictionaries of every company’s id, ticker and name."""
    rows = _fetchall("SELECT id, ticker, name FROM companies ORDER BY id")
    return [dict(id=r[0], ticker=r[1], name=r[2]) for r in rows]


def find_company_ticker_by_partial_name(partial_name: str):
    """Return the ticker symbol of the first company whose *name* contains the
    supplied case-insensitive substring. Example: ``find_company_ticker_by_partial_name("packaging")`` → "PCA".
    Raises ValueError if no match can be found.
    """
    like = f"%{partial_name.lower()}%"
    row = _fetchone(
        "SELECT ticker FROM companies WHERE lower(name) LIKE ? ORDER BY id LIMIT 1",
        (like,),
    )
    if row is None:
        raise ValueError("No company found matching that substring.")
    return row[0]


def get_company_id_by_ticker(ticker: str):
    """Return the *internal* numeric company_id for the specified ticker."""
    row = _fetchone("SELECT id FROM companies WHERE ticker = ?", (ticker,))
    if row is None:
        raise ValueError("Unknown ticker symbol.")
    return row[0]


def fetch_financial_fact(company_id: int, year: int, fact: str):
    """Retrieve the numeric *value* of a particular fact (e.g. "net_sales") for
    the given company and year.
    """
    row = _fetchone(
        """
        SELECT value FROM financial_facts
         WHERE company_id = ? AND year = ? AND fact = ?
        """,
        (company_id, year, fact),
    )
    if row is None:
        raise ValueError("Requested fact not found for the specified entity.")
    return row[0]

# ------------------------- convenience / math helpers ----------------------

def calculate_percentage(numerator: float, denominator: float, precision: int = 2):
    """Return (numerator / denominator) * 100 rounded to *precision* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero.")
    return round((numerator / denominator) * 100, precision)

# ---------------------------------------------------------------------------
# DISTRACTOR / NON-ESSENTIAL TOOLS (the agent can call them but they are not
# needed to answer the question – they simply add noise to the tool space)
# ---------------------------------------------------------------------------

def get_operating_expenses(company_id: int, year: int):
    """Return operating expenses for a company/year (might be computed crudely in the DB)."""
    return fetch_financial_fact(company_id, year, "operating_expenses")


def list_available_facts(company_id: int, year: int):
    """Return a list of *fact names* available for the specified year (decoy)."""
    rows = _fetchall(
        "SELECT fact FROM financial_facts WHERE company_id = ? AND year = ? ORDER BY fact",
        (company_id, year),
    )
    return [r[0] for r in rows]


def get_random_financial_fact(year: int):
    """Return some arbitrary fact (company, metric, value) for the provided year. Pure distraction."""
    row = _fetchone(
        """
        SELECT c.ticker, f.fact, f.value
          FROM financial_facts f
     JOIN companies c ON c.id = f.company_id
         WHERE f.year = ?
         LIMIT 1
        """,
        (year,),
    )
    if row is None:
        raise ValueError("No data for that year.")
    return {"ticker": row[0], "fact": row[1], "value": row[2]}
