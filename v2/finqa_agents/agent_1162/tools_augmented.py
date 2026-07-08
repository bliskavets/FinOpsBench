import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

"""
Augmented Tool Set
==================
These tools operate on the **augmented** synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  The schema is intentionally
normalized, therefore an agent normally must combine several tools to recover
information that – in the non-augmented world – could be fetched through one
simple query.

Schema recap (relevant parts)
-----------------------------
compensation_category(id, name)
fiscal_year(id, year)
expense_fact(id, category_id, fiscal_year_id, amount_thousands)

Only high-level abstractions over the above tables are exposed – _direct_ free
SQL access is **not** provided.

Besides the mission-critical helpers we expose a couple of *distractor* tools
interacting with business segments so that the search space becomes noisier.
"""

###############################################################################
# Internal helpers (NOT exported as tools)                                    #
###############################################################################
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _ro_connection():
    """Return a **read-only** SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single(query: str, params: Tuple = ()) -> Union[int, float, str]:
    with _ro_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for: {query!r} {params!r}")
        return row[0]

###############################################################################
# Public tools – available to the agent                                       #
###############################################################################

def get_compensation_category_id(name: str) -> int:
    """Return the primary-key ID of the compensation *category*.

    Example
    -------
    >>> get_compensation_category_id("restricted stock")
    1
    """
    return _fetch_single(
        "SELECT id FROM compensation_category WHERE lower(name)=lower(?)", (name,)
    )


def get_fiscal_year_id(year: int) -> int:
    """Return the primary-key ID of a given *year* (e.g. 2005 → 6)."""
    return _fetch_single("SELECT id FROM fiscal_year WHERE year=?", (year,))


def fetch_expense_amount(category_id: int, fiscal_year_id: int) -> float:
    """Return the expense amount (in thousands USD) for the given FK IDs."""
    return _fetch_single(
        """
        SELECT amount_thousands FROM expense_fact
        WHERE category_id=? AND fiscal_year_id=?
        """,
        (category_id, fiscal_year_id),
    )


def list_years_for_category(category_id: int) -> List[int]:
    """Return **chronologically ordered** fiscal years for which the category has data."""
    with _ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT fy.year FROM expense_fact ef
            JOIN fiscal_year fy ON fy.id = ef.fiscal_year_id
            WHERE ef.category_id=?
            ORDER BY fy.year
            """,
            (category_id,),
        )
        return [row[0] for row in cur.fetchall()]


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Utility to format *part / whole × 100* with a trailing percent sign."""
    if whole == 0:
        raise ZeroDivisionError("'whole' cannot be zero")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"

# --------------------------------------------------------------------------- #
#                 Distractor utilities – not needed for the answer            #
# --------------------------------------------------------------------------- #

def list_business_segments() -> List[str]:
    """Return all business segment names (purely for noise)."""
    with _ro_connection() as conn:
        cur = conn.execute("SELECT name FROM business_segment ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_segment_allocation_percent(expense_fact_id: int, segment_name: str) -> float:
    """Return allocation percentage of *expense_fact_id* to *segment_name*.

    Serves no purpose for the core question but may lure the agent into a dead
    end if it pursues segment analytics.
    """
    query = (
        """
        SELECT seb.allocation_pct
        FROM segment_expense_bridge seb
        JOIN business_segment bs ON bs.id = seb.segment_id
        WHERE seb.expense_fact_id=? AND lower(bs.name)=lower(?)
        """
    )
    return _fetch_single(query, (expense_fact_id, segment_name))
