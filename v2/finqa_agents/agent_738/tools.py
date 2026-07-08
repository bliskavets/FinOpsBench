import sqlite3
from pathlib import Path
from typing import Optional, Tuple

# Default location of the synthetic database (created by synthetic_db_generator.py)
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#######################################################################
#                               TOOLS                                #
#######################################################################
# IMPORTANT: These functions constitute the public tool interface that
#            the agent will be able to call.  They purposefully provide
#            *just enough* access to the data to answer the question,
#            while hiding the underlying SQL and forcing the agent to
#            combine multiple calls to obtain the final answer.
#######################################################################

def _open_conn(db_path: Optional[Path] = None):
    """Internal helper to open a read-only SQLite connection."""
    db_file = (db_path or DB_PATH).expanduser().resolve()
    if not db_file.exists():
        raise FileNotFoundError(
            f"Database file not found at {db_file}. Run synthetic_db_generator.py first."
        )
    # `check_same_thread=False` allows tools to be called from different threads if needed
    return sqlite3.connect(f"file:{db_file}?mode=ro", uri=True, check_same_thread=False)


# --------------------------------------------------------------------
# Primary information-retrieval tools (needed for the official plan)
# --------------------------------------------------------------------

def get_total_contractual_obligations(fiscal_year: int) -> float:
    """Return the *total* contractual obligations (in millions USD) for a given fiscal year."""
    query = """
        SELECT total
        FROM contractual_obligations
        WHERE fiscal_year = ? AND category = 'total'
    """
    with _open_conn() as conn:
        cur = conn.execute(query, (fiscal_year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total obligations found for fiscal year {fiscal_year}")
        return row[0]


def get_contractual_obligation_category_total(
    fiscal_year: int, category: str
) -> float:
    """Return the *total* amount (in millions USD) for a specific category in a given fiscal year.

    Example categories include:
      - "long-term debt"
      - "lease obligations"
      - "purchase obligations"
    The function is case-insensitive with respect to `category`.
    """
    query = """
        SELECT total
        FROM contractual_obligations
        WHERE fiscal_year = ? AND LOWER(category) = LOWER(?)
    """
    with _open_conn() as conn:
        cur = conn.execute(query, (fiscal_year, category))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Category '{category}' not found for fiscal year {fiscal_year}"
            )
        return row[0]

# --------------------------------------------------------------------
# Supplementary / distractor tools (not strictly required, but present
# to create alternative paths and potential traps for the agent).
# --------------------------------------------------------------------

def list_available_categories(fiscal_year: int) -> Tuple[str, ...]:
    """Return a tuple with all contractual-obligation categories recorded for the year."""
    query = """
        SELECT category FROM contractual_obligations WHERE fiscal_year = ?
    """
    with _open_conn() as conn:
        rows = conn.execute(query, (fiscal_year,)).fetchall()
        return tuple(r[0] for r in rows)


def get_time_bucket_breakdown(
    fiscal_year: int, category: str
) -> Tuple[float, float, float, float]:
    """Return the (<1yr, 1-3yrs, 3-5yrs, >5yrs) breakdown (in millions USD).

    Provided mainly as additional context; not mandatory for solving the main task.
    """
    query = """
        SELECT lt1, y1_3, y3_5, after5
        FROM contractual_obligations
        WHERE fiscal_year = ? AND LOWER(category) = LOWER(?)
    """
    with _open_conn() as conn:
        cur = conn.execute(query, (fiscal_year, category))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Category '{category}' not found for fiscal year {fiscal_year}"
            )
        return row  # returns a 4-tuple

# Public objects automatically exposed to the agent (smolagents will
# introspect the module). We explicitly specify the callables here.
__all__ = [
    "get_total_contractual_obligations",
    "get_contractual_obligation_category_total",
    "list_available_categories",
    "get_time_bucket_breakdown",
]