import sqlite3
from typing import List

"""
Augmented toolset for interacting with the synthetic_finance.db **without** exposing raw
SQL to the language-model agent.
The underlying DB schema (created by `synthetic_db_generator_augmented.py`) is now more
complex and contains noise tables/rows.  These helpers provide a safe, abstracted
interface the agent can call.  All heavy SQL lifting is hidden here.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed as tools, internal only)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_category_id(category_name: str) -> int:
    rows = _query_db("SELECT id FROM categories WHERE LOWER(name)=LOWER(?)", (category_name,))
    if not rows:
        raise ValueError(f"Unknown financial category: {category_name}")
    return rows[0][0]


def _get_statement_id(year: int, statement_type: str) -> int:
    rows = _query_db(
        "SELECT id FROM statements WHERE year=? AND statement_type=?", (year, statement_type)
    )
    if not rows:
        raise ValueError(f"No statement for year={year}, type={statement_type}")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_statement_types() -> List[str]:
    """Return every distinct statement_type present in the DB (e.g., cashflow)."""
    rows = _query_db("SELECT DISTINCT statement_type FROM statements")
    return [r[0] for r in rows]


def list_financial_categories() -> List[str]:
    """Return canonical names of all available financial categories."""
    rows = _query_db("SELECT name FROM categories ORDER BY name")
    return [r[0] for r in rows]


def list_synonyms_for_category(category_name: str) -> List[str]:
    """Return every registered synonym for a canonical category name."""
    rows = _query_db(
        "SELECT synonym FROM category_synonyms WHERE canonical_name=?", (category_name,)
    )
    return [r[0] for r in rows]


def resolve_category_synonym(alias: str) -> str:
    """Given an alias (synonym / abbreviation), return the canonical category name."""
    rows = _query_db(
        "SELECT canonical_name FROM category_synonyms WHERE LOWER(synonym)=LOWER(?)", (alias,)
    )
    if rows:
        return rows[0][0]
    # If not found, we assume the alias might already be canonical
    rows = _query_db("SELECT name FROM categories WHERE LOWER(name)=LOWER(?)", (alias,))
    if rows:
        return rows[0][0]
    raise ValueError(f"Alias '{alias}' does not map to any known category")


def get_available_years_for_statement(statement_type: str) -> List[int]:
    """Return sorted list of years for which a given statement type exists."""
    rows = _query_db(
        "SELECT DISTINCT year FROM statements WHERE statement_type=? ORDER BY year",
        (statement_type,),
    )
    return [r[0] for r in rows]


def get_amount_for_category_year(
    category_name: str, year: int, statement_type: str = "cashflow"
) -> float:
    """
    Return the numeric amount for the specified (category, year, statement_type).
    The helper looks up the necessary ids under the hood.
    """
    cat_id = _get_category_id(category_name)
    stmt_id = _get_statement_id(year, statement_type)
    rows = _query_db(
        "SELECT amount FROM line_items WHERE statement_id=? AND category_id=?",
        (stmt_id, cat_id),
    )
    if not rows:
        raise ValueError(
            f"No amount for {category_name} in {year} ({statement_type} statement)."
        )
    return float(rows[0][0])


def calculate_percentage_change(previous_amount: float, current_amount: float) -> float:
    """Compute ((current - previous) / previous) * 100, rounded to 1 decimal."""
    if previous_amount == 0:
        raise ZeroDivisionError("Previous amount is zero – cannot compute percentage change.")
    pct = (current_amount - previous_amount) / previous_amount * 100.0
    return round(pct, 1)
