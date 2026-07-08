import sqlite3
from pathlib import Path
from typing import List

"""
Augmented tools for interacting with the richer synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The objective answer (31%) is **not** hard-coded anywhere; instead, it can be
retrieved through a sequence of tool calls that oblige the agent to:
  1. Resolve a company name to its primary key (company_id).
  2. Resolve an account name to its primary key (account_id).
  3. Pull the four quarterly numbers that make up the annual SG&A rent expense
     for each relevant year.
  4. Aggregate those quarterly amounts to an annual figure.
  5. Compute the percentage change between 2015 and 2016.

Numerous superfluous helper tools are provided to increase the action space and
potentially mislead naïve policies (e.g. competitor data, other accounts).  The
*correct* plan, however, requires only a subset of the functions below.
"""

###############################################################################
# Internal helpers
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB not found at {_DB_PATH}. Have you run the DB generator?"
        )
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Core tools needed for the optimal plan
###############################################################################

def get_company_id_by_name(company_name: str) -> str:
    """Return the canonical company_id (ticker-like key) for a given company name.

    Example: "Under Armour, Inc." → "UA"
    """
    with _get_connection() as conn:
        res = conn.execute(
            "SELECT company_id FROM companies WHERE company_name = ?;",
            (company_name,),
        ).fetchone()
        if res is None:
            raise ValueError(f"Company name '{company_name}' not found.")
        return res["company_id"]


def get_account_id_by_name(account_name: str) -> str:
    """Return the account_id for a human-readable SG&A account name.

    Example: "Rent Expense (SG&A)" → "RENT"
    """
    with _get_connection() as conn:
        res = conn.execute(
            "SELECT account_id FROM accounts WHERE account_name = ?;",
            (account_name,),
        ).fetchone()
        if res is None:
            raise ValueError(f"Account name '{account_name}' not found.")
        return res["account_id"]


def get_quarterly_expense(company_id: str, account_id: str, fiscal_year: int) -> List[float]:
    """Fetch the four quarterly expense amounts (in millions) for the specified key.

    Returns a list ordered by fiscal_quarter [Q1, Q2, Q3, Q4].
    """
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT fiscal_quarter, amount_million
            FROM sgna_expenses_quarterly
            WHERE company_id = ?
              AND account_id = ?
              AND fiscal_year = ?
            ORDER BY fiscal_quarter ASC;
            """,
            (company_id, account_id, fiscal_year),
        ).fetchall()
        if len(rows) != 4:
            raise ValueError(
                f"Expected 4 quarters for {company_id}-{account_id}-{fiscal_year}, found {len(rows)}."
            )
        return [row["amount_million"] for row in rows]


def compute_total_from_quarters(quarterly_amounts: List[float]) -> float:
    """Aggregate a list of four quarterly amounts into a single annual total."""
    if len(quarterly_amounts) != 4:
        raise ValueError("Exactly 4 quarterly values are required to compute an annual total.")
    return round(sum(quarterly_amounts), 2)


def calculate_percentage_change(old_value: float, new_value: float) -> str:
    """Return the percent change from `old_value` ➜ `new_value`, rounded, e.g., "31%"."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    pct = round((new_value - old_value) / old_value * 100)
    return f"{int(pct)}%"

###############################################################################
# Additional (potentially distracting) utilities
###############################################################################

def list_companies() -> List[str]:
    """Return a list of all company names present in the dataset."""
    with _get_connection() as conn:
        return [row[0] for row in conn.execute("SELECT company_name FROM companies ORDER BY company_name;").fetchall()]


def get_random_expense_samples(account_id: str, limit: int = 5) -> List[dict]:
    """Return random rows from sgna_expenses_quarterly for exploratory purposes (distractor)."""
    with _get_connection() as conn:
        conn.execute("PRAGMA case_sensitive_like = OFF;")
        query = (
            "SELECT company_id, fiscal_year, fiscal_quarter, amount_million "
            "FROM sgna_expenses_quarterly WHERE account_id = ? "
            "ORDER BY RANDOM() LIMIT ?;"
        )
        rows = conn.execute(query, (account_id, limit)).fetchall()
        return [dict(row) for row in rows]

__all__ = [
    # Essential tools
    "get_company_id_by_name",
    "get_account_id_by_name",
    "get_quarterly_expense",
    "compute_total_from_quarters",
    "calculate_percentage_change",
    # Extras (noise)
    "list_companies",
    "get_random_expense_samples",
]
