import sqlite3
from typing import List, Tuple

# Path to the augmented database produced by ``synthetic_db_generator_augmented.py``
DATABASE_PATH = "synthetic_finance.db"


# -------------------------------------------------
# Internal helper – NOT exposed as a tool to agents
# -------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility that executes a read-only SQL query against the synthetic DB."""
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------
# Public tools available to the language model
# ---------------------------------------

def list_companies() -> List[str]:
    """Return every company / index name stored in the finance database."""
    rows = _query_db("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def get_company_sector(company: str) -> str:
    """Return the declared sector for a given company (informational / decoy)."""
    rows = _query_db("SELECT sector FROM companies WHERE name = ?", (company,))
    if not rows:
        raise ValueError(f"Company {company!r} not found in database.")
    return rows[0][0]


def get_baseline_investment() -> float:
    """Return the baseline amount assumed to be invested at the starting date (always 100)."""
    rows = _query_db("SELECT amount FROM baseline_investment WHERE id = 1")
    return rows[0][0]


def list_metric_names() -> List[str]:
    """Return all metric names present in the DB (e.g. cumulative_value, monthly_return …)."""
    rows = _query_db("SELECT name FROM metrics ORDER BY name")
    return [r[0] for r in rows]


def get_years_available_for_company(company: str, metric_name: str = "cumulative_value") -> List[int]:
    """Return every year for which *metric_name* exists for *company*."""
    rows = _query_db(
        """
        SELECT ycm.year
        FROM yearly_company_metrics AS ycm
        JOIN companies AS c ON c.id = ycm.company_id
        JOIN metrics  AS m ON m.id = ycm.metric_id
        WHERE c.name = ? AND m.name = ?
        ORDER BY ycm.year
        """,
        (company, metric_name),
    )
    return [r[0] for r in rows]


def get_metric_value(company: str, year: int, metric_name: str) -> float:
    """Return *metric_name* value for *company* in *year*.

    Example: get_metric_value("Edwards Lifesciences", 2016, "cumulative_value") -> 265.06
    """
    rows = _query_db(
        """
        SELECT ycm.value
        FROM yearly_company_metrics AS ycm
        JOIN companies AS c ON c.id = ycm.company_id
        JOIN metrics  AS m ON m.id = ycm.metric_id
        WHERE c.name = ? AND ycm.year = ? AND m.name = ?
        """,
        (company, year, metric_name),
    )
    if not rows:
        raise ValueError(
            f"No value for metric {metric_name!r} found for {company!r} in {year}."
        )
    return rows[0][0]


def calculate_percentage_return(initial_amount: float, final_amount: float) -> float:
    """Convert *initial_amount* and *final_amount* into a *percentage* return.

    The result is rounded to the nearest integer.
    """
    if initial_amount == 0:
        raise ZeroDivisionError("Initial amount cannot be zero.")
    return round(((final_amount - initial_amount) / initial_amount) * 100)


# -----------------------------
# Distracting / decoy tools
# -----------------------------

def get_monthly_return(company: str, year: int) -> float:
    """Return a synthetic *monthly* return for the company & year (not useful for the main task)."""
    return get_metric_value(company, year, "monthly_return")


def get_dividend_yield(company: str, year: int) -> float:
    """Return the dividend yield for the specified company & year (decoy)."""
    return get_metric_value(company, year, "dividend_yield")