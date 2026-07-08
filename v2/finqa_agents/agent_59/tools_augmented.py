"""tools_augmented.py
Extended toolset that operates on the augmented synthetic_finance.db created by
synthetic_db_generator_augmented.py.  The goal is to expose higher-level helper
functions instead of raw SQL so that an LLM agent must chain several tool calls
in order to solve the target problem.  A handful of extra / distractor tools are
also provided – they are perfectly valid but not required for the shortest
solution path.
"""

from pathlib import Path
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH} was not found. Run "
            "synthetic_db_generator_augmented.py first."
        )


def _fetch_one(query: str, params: tuple):
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row


# ---------------------------------------------------------------------------
# Core tools (useful for the target question)
# ---------------------------------------------------------------------------

def get_minimum_commitment_amount_for_year(year_label: str) -> int:
    """Return the minimum (i.e. contractually guaranteed) sponsorship / marketing
    payment amount for a given year label.  Amount is returned as an **integer
    number of US dollars**.
    """
    row = _fetch_one(
        """
        SELECT sc.amount
        FROM sponsorship_commitments sc
        JOIN years y ON y.year_id = sc.year_id
        WHERE y.year_label = ? AND sc.commitment_type = 'minimum'
        """,
        (year_label,),
    )
    if row is None:
        raise ValueError(f"No minimum commitment found for year label: {year_label}")
    return row[0]


def get_total_minimum_sponsorship_commitments() -> int:
    """Return the pre-computed total value of all *minimum* sponsorship/marketing
    commitments across the disclosure period.  Amount is returned as an integer.
    """
    row = _fetch_one(
        "SELECT total_amount FROM summary_totals WHERE commitment_type = 'minimum';",
        tuple(),
    )
    if row is None:
        raise RuntimeError("Total minimum commitment not found in summary_totals table.")
    return row[0]


def calculate_percentage_whole(numerator: int, denominator: int) -> str:
    """Return the whole-number percentage string (e.g. "12%") for the ratio
    numerator / denominator.  Rounds to the nearest integer.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is zero.")
    pct = round(numerator / denominator * 100)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not necessary but plausible)
# ---------------------------------------------------------------------------

def list_year_labels() -> List[str]:
    """Return all distinct year labels present in the database (sorted)."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year_label FROM years ORDER BY year_label;")
        return [row[0] for row in cur.fetchall()]


def get_commitment_types() -> List[str]:
    """Return the list of distinct commitment_type values stored in
    sponsorship_commitments (e.g. minimum, bonus, royalty)."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT commitment_type FROM sponsorship_commitments ORDER BY commitment_type;")
        return [row[0] for row in cur.fetchall()]


def get_commitment_amount_by_type(year_label: str, commitment_type: str) -> int:
    """Generic accessor that returns the commitment amount for a given year label &
    commitment_type.  Useful, but for the target problem the agent should pick
    commitment_type == 'minimum'."""
    row = _fetch_one(
        """
        SELECT sc.amount
        FROM sponsorship_commitments sc
        JOIN years y ON y.year_id = sc.year_id
        WHERE y.year_label = ? AND sc.commitment_type = ?
        """,
        (year_label, commitment_type),
    )
    if row is None:
        raise ValueError(
            f"No commitment found for year '{year_label}' with type '{commitment_type}'"
        )
    return row[0]


def get_marketing_categories() -> List[str]:
    """Return all marketing categories tracked in the marketing_categories table.
    Completely irrelevant to the answer – provided to mislead inattentive agents."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM marketing_categories ORDER BY category_name;")
        return [row[0] for row in cur.fetchall()]


def get_bonus_commitment_amount_for_year(year_label: str) -> int:
    """Return the *bonus* commitment amount for a given year label.  This is a
    distractor – the bonus payments are not used to compute the sought
    percentage but resemble plausible financial data that could trip up an
    incautious reasoning chain."""
    try:
        return get_commitment_amount_by_type(year_label, "bonus")
    except ValueError:
        # When no bonus for that year: return 0 to keep the signature simple
        return 0
