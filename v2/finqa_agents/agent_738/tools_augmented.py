import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

"""
This file exposes *augmented* tools that operate on the richer database
created by `synthetic_db_generator_augmented.py`.

Design principles:
1.  Only high-level, business-language functions are visible to an agent.
    All SQL complexities are hidden inside this module.
2.  Several complementary / distractor tools are provided.  The *minimal*
    path to the answer requires more than one tool call ( ≥ 2 hops):
        • Step 1 – obtain the list of categories that constitute the
          company-defined contractual-obligations total.
        • Step 2 – for each category retrieve its fiscal-year amount.
        • Step 3 – calculate the percentage of the long-term-debt amount
          in the computed total.
3.  Some tools intentionally surface additional, irrelevant details that
    could mislead an agent that does not reason carefully.
"""

################################################################################
#                             Internal helpers                                  #
################################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn(db_path: Optional[Path] = None):
    db_file = (db_path or _DB_PATH).expanduser().resolve()
    if not db_file.exists():
        raise FileNotFoundError(
            f"Database file not found at {db_file}.  Run the DB generator first."
        )
    # open read-only connection
    return sqlite3.connect(f"file:{db_file}?mode=ro", uri=True, check_same_thread=False)


################################################################################
#                                CORE TOOLS                                    #
################################################################################


def get_category_id(category_name: str) -> int:
    """Return the integer *category_id* for a given obligation‐category name.

    Example:  get_category_id("long-term debt")  → 1
    The lookup is case-insensitive.
    """
    query = "SELECT category_id FROM obligation_categories WHERE LOWER(name)=LOWER(?)"
    with _open_conn() as conn:
        cur = conn.execute(query, (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category_name}' not found in the database.")
        return row[0]


def get_obligation_total_by_category(
    fiscal_year: int, category_name: str
) -> float:
    """Return the *total* amount (in millions USD) for a category in a year."""
    cat_id = get_category_id(category_name)
    query = """
        SELECT total
          FROM obligations_summary
         WHERE fiscal_year = ? AND category_id = ?
    """
    with _open_conn() as conn:
        cur = conn.execute(query, (fiscal_year, cat_id))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No obligations summary found for {category_name!r} in FY {fiscal_year}."
            )
        return row[0]


def get_core_contractual_categories() -> Tuple[str, ...]:
    """Return the tuple of category *names* that the company includes in its
    officially reported contractual-obligations total.

    These core categories are derived from the narrative disclosure and
    match the rows presented in the company’s table (long-term debt, lease
    obligations, purchase obligations).
    """
    return (
        "long-term debt",
        "lease obligations",
        "purchase obligations",
    )


################################################################################
#                             SUPPLEMENTARY TOOLS                              #
################################################################################


def list_all_categories() -> Tuple[str, ...]:
    """Return a tuple with the names of *all* obligation categories stored in
    the database (includes distractors)."""
    query = "SELECT name FROM obligation_categories ORDER BY name"
    with _open_conn() as conn:
        rows = conn.execute(query).fetchall()
        return tuple(r[0] for r in rows)


def get_breakdown_for_category(
    fiscal_year: int, category_name: str
) -> List[Tuple[str, float]]:
    """Return a list of (time-bucket, amount) pairs for a category & year.

    Example output:
        [('>5', 2281.8), ('1-3', 48.5), ('3-5', 1226.9), ('<1', 18.2)]
    The order of buckets is the natural database order.
    This tool is provided mostly as noise; it is *not* required to answer
    the headline question.
    """
    cat_id = get_category_id(category_name)
    query = """
        SELECT bucket, amount
          FROM obligations_breakdown
         WHERE fiscal_year = ? AND category_id = ?
    """
    with _open_conn() as conn:
        return conn.execute(query, (fiscal_year, cat_id)).fetchall()


def get_fiscal_year_metadata(fiscal_year: int) -> Dict[str, str]:
    """Retrieve currency and note for a fiscal year (purely informational)."""
    query = "SELECT reporting_currency, note FROM fiscal_year_info WHERE fiscal_year=?"
    with _open_conn() as conn:
        row = conn.execute(query, (fiscal_year,)).fetchone()
        if row is None:
            raise ValueError(f"No metadata found for fiscal year {fiscal_year}.")
        return {"currency": row[0], "note": row[1]}


# Public symbols that the agent framework should expose
__all__ = [
    # Core, must-use tools
    "get_category_id",
    "get_obligation_total_by_category",
    "get_core_contractual_categories",
    # Supplementary / noise tools
    "list_all_categories",
    "get_breakdown_for_category",
    "get_fiscal_year_metadata",
]
