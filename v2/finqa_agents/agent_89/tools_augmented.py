import sqlite3
from typing import List, Tuple, Dict

"""
Augmented toolset that interacts with the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.
The objective is to expose enough granular functions so that retrieving the
required information (percentage of non-recourse debt maturing in 2015)
needs several hops, while simultaneously adding extra – potentially
misleading – utilities.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal low-level helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a connection to the synthetic finance DB (read-only)."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_year_id(year_label: str) -> int:
    """Return the surrogate primary-key ID for a given year label (e.g. "2015")."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT id FROM years WHERE LOWER(label)=LOWER(?)", (year_label,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown year label: {year_label}")
        return row[0]

def get_debt_category_id(category_name: str) -> int:
    """Return the surrogate ID for a debt category (e.g. "non-recourse")."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT id FROM debt_categories WHERE LOWER(name)=LOWER(?)", (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown debt category: {category_name}")
        return row[0]

def get_debt_maturity_amount(year_id: int, category_id: int) -> int:
    """
    Return the amount of debt (in USD millions) that matures in the specified
    *year* and *category*.
    The parameters are IDs obtained via `get_year_id` and `get_debt_category_id`.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM debt_maturities
            WHERE year_id=? AND category_id=?
            """,
            (year_id, category_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No maturity record for year_id={year_id}, category_id={category_id}"
            )
        return row[0]

def get_debt_total_amount(category_id: int) -> int:
    """Return the *total* outstanding amount (in USD millions) for a category."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT total_amount_millions FROM debt_totals WHERE category_id=?",
            (category_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total figure for category_id={category_id}")
        return row[0]

def list_debt_categories() -> List[str]:
    """Return the list of all debt category names present in the database."""
    with _connect() as conn:
        cur = conn.execute("SELECT name FROM debt_categories ORDER BY name")
        return [r[0] for r in cur.fetchall()]

def list_year_labels() -> List[str]:
    """Return all year labels (e.g. "2014", "thereafter") sorted as stored."""
    with _connect() as conn:
        cur = conn.execute("SELECT label FROM years ORDER BY id")
        return [r[0] for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (not needed for the correct answer)
# ---------------------------------------------------------------------------

def summarise_interest_rate_derivatives() -> List[Tuple[str, int, float, int]]:
    """
    Return a list of tuples describing outstanding interest-rate derivatives:
      (derivative_type, notional_millions, fixed_rate, expiry_year)
    This information is unrelated to the target question.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT derivative_type, notional_millions, fixed_rate, expiry_year FROM interest_rate_derivatives"
        )
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Export a registry so that agent.py can automatically add every callable.
# ---------------------------------------------------------------------------

TOOLS = [
    get_year_id,
    get_debt_category_id,
    get_debt_maturity_amount,
    get_debt_total_amount,
    list_debt_categories,
    list_year_labels,
    summarise_interest_rate_derivatives,  # intentionally irrelevant
]
