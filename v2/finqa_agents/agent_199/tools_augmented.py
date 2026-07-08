import os
import sqlite3
from functools import lru_cache
from typing import List

"""
Augmented tool-set for the *normalised* synthetic database produced by
``synthetic_db_generator_augmented.py``.

Schema recap (read-only for the agent):
    obligation_category(id, name)
    maturity_bucket(id, label, start_years, end_years, bucket_order)
    fiscal_obligation(id, fiscal_year, category_id, maturity_bucket_id, amount_millions)

The agent is expected to:
1. Identify the fiscal year of interest (2011, derived from the scenario).
2. Query the *aggregate* contractual-cash-obligation amounts for that year –
   once for the "total" bucket (denominator) and once for the "<1y" bucket
   (numerator).
3. Convert the ratio into a human-readable percentage string via the helper
   ``compute_percentage``.

The tool interface purposefully forces at least a two-hop trajectory while
sprinkling in decoy tools that can mislead superficial agents.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)                                
# ---------------------------------------------------------------------------

_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached, read-only connection to the SQLite database."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}'. Have you run the generator?"
        )
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_amount(category: str, fiscal_year: int, bucket_label: str) -> float:
    """Low-level fetch of a single amount (in millions).

    Parameters
    ----------
    category       : obligation category name (case-insensitive)
    fiscal_year    : e.g. 2011
    bucket_label   : one of '<1y', '1-3y', '4-5y', '>5y', 'total'
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT f.amount_millions
          FROM fiscal_obligation AS f
          JOIN obligation_category AS c  ON c.id = f.category_id
          JOIN maturity_bucket    AS m  ON m.id = f.maturity_bucket_id
         WHERE lower(c.name) = lower(?)
           AND f.fiscal_year     = ?
           AND m.label           = ?
         LIMIT 1;
        """,
        (category, fiscal_year, bucket_label),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No amount found for category='{category}', year={fiscal_year}, bucket='{bucket_label}'."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)                                        
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years available in the database (ascending order)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT fiscal_year FROM fiscal_obligation ORDER BY fiscal_year;")
    return [row[0] for row in cur.fetchall()]


def list_obligation_categories() -> List[str]:
    """Return every obligation category name present in the database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM obligation_category ORDER BY name;")
    return [row[0] for row in cur.fetchall()]


def get_total_contractual_cash_obligations(fiscal_year: int) -> float:
    """Total contractual cash obligations for *fiscal_year* (in millions)."""
    return _fetch_amount("total contractual cash obligations", fiscal_year, "total")


def get_contractual_cash_due_within_one_year(fiscal_year: int) -> float:
    """Contractual cash obligations maturing in <1 year for *fiscal_year* (in millions)."""
    return _fetch_amount("total contractual cash obligations", fiscal_year, "<1y")


def compute_percentage(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Return ``(numerator / denominator) * 100`` as a pct string, rounded."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentages.")
    pct = (numerator / denominator) * 100
    pct_rounded = round(pct, round_to)
    if round_to == 0:
        return f"{int(pct_rounded)}%"
    return f"{pct_rounded:.{round_to}f}%"

# ---------------------------------------------------------------------------
# Decoy / distractor tools (not needed for correct answer)                   
# ---------------------------------------------------------------------------

def get_long_term_debt_due_within_one_year(fiscal_year: int) -> float:
    """Return the amount of *long-term debt* maturing in <1 year (in millions)."""
    return _fetch_amount("long-term debt", fiscal_year, "<1y")


def list_maturity_buckets() -> List[str]:
    """Return the maturity bucket labels (e.g. '<1y', '1-3y', …)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT label FROM maturity_bucket ORDER BY bucket_order;")
    return [row[0] for row in cur.fetchall()]

# What should be importable by the evaluation harness
__all__ = [
    "list_fiscal_years",
    "list_obligation_categories",
    "get_total_contractual_cash_obligations",
    "get_contractual_cash_due_within_one_year",
    "compute_percentage",
    "get_long_term_debt_due_within_one_year",
    "list_maturity_buckets",
]