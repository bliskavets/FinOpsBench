import os
import sqlite3
from typing import List, Optional, Tuple, Dict

"""
Augmented tools for interacting with the synthetic_finance.db database that was
created by `synthetic_db_generator_augmented.py`.

The schema (refresher):
    categories(id, name)
    obligation_summaries(id, fiscal_year, category_id, total)
    obligation_breakdowns(id, summary_id, period_code, amount)

Period‐code legend (stored in obligation_breakdowns.period_code):
    LT1   →  less than 1 year
    Y1_3 →  1-3 years
    Y4_5 →  4-5 years
    GT5  →  over 5 years

NOTE:  All monetary amounts are stored “in millions”.  It is the caller’s
responsibility to decide whether to keep or scale these values for further
calculations.
"""

###############################################################################
#                              DB CONNECTION                                 #
###############################################################################

DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper – run SELECT and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
#                                   TOOLS                                    #
###############################################################################

# ---------------------------------------------------------------------------
#  Discovery helpers
# ---------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return every category name stored in the database (order arbitrary)."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def list_categories_for_year(fiscal_year: int) -> List[str]:
    """Return categories that have *any* obligation data for the given year."""
    rows = _fetchall(
        """
        SELECT DISTINCT c.name
        FROM categories c
        JOIN obligation_summaries s ON s.category_id = c.id
        WHERE s.fiscal_year = ?
        ORDER BY c.name;
        """,
        (fiscal_year,),
    )
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#  Category / Summary resolution
# ---------------------------------------------------------------------------

def get_category_id(category_name: str) -> Optional[int]:
    """Return the numeric id for a given category name (case-insensitive)."""
    row = _fetchone(
        "SELECT id FROM categories WHERE LOWER(name) = LOWER(?) LIMIT 1;",
        (category_name,),
    )
    return row[0] if row else None


def get_summary_id(fiscal_year: int, category_name: str) -> Optional[int]:
    """Resolve (year, category) → summary_id, or None if not found."""
    row = _fetchone(
        """
        SELECT s.id
        FROM obligation_summaries s
        JOIN categories c ON c.id = s.category_id
        WHERE s.fiscal_year = ? AND LOWER(c.name) = LOWER(?)
        LIMIT 1;
        """,
        (fiscal_year, category_name),
    )
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  Monetary values – high-level
# ---------------------------------------------------------------------------

def get_total_obligation(fiscal_year: int, category_name: str) -> Optional[float]:
    """Return the *total* contractual obligation (in millions)."""
    row = _fetchone(
        """
        SELECT s.total
        FROM obligation_summaries s
        JOIN categories c ON c.id = s.category_id
        WHERE s.fiscal_year = ? AND LOWER(c.name) = LOWER(?)
        LIMIT 1;
        """,
        (fiscal_year, category_name),
    )
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  Monetary values – period breakdowns
# ---------------------------------------------------------------------------

_PERIOD_DESC_TO_CODE: Dict[str, str] = {
    "less than 1 year": "LT1",
    "1-3 years": "Y1_3",
    "4-5 years": "Y4_5",
    "over 5 years": "GT5",
}


def list_period_codes() -> Dict[str, str]:
    """Return a dict mapping period descriptions → period codes."""
    return dict(_PERIOD_DESC_TO_CODE)


def translate_period_description(description: str) -> Optional[str]:
    """Convert human description (case-insensitive) to internal period_code."""
    for desc, code in _PERIOD_DESC_TO_CODE.items():
        if desc.lower() == description.lower():
            return code
    return None


def get_breakdown_amount(
    fiscal_year: int, category_name: str, period_description: str
) -> Optional[float]:
    """
    Return the contractual-obligation amount (in millions) for a given period.
    `period_description` must be one of the following (case-insensitive):
        • "less than 1 year"
        • "1-3 years"
        • "4-5 years"
        • "over 5 years"
    """
    code = translate_period_description(period_description)
    if code is None:
        return None

    row = _fetchone(
        """
        SELECT b.amount
        FROM obligation_breakdowns b
        JOIN obligation_summaries s  ON s.id = b.summary_id
        JOIN categories          c  ON c.id = s.category_id
        WHERE s.fiscal_year = ?
          AND LOWER(c.name) = LOWER(?)
          AND b.period_code   = ?
        LIMIT 1;
        """,
        (fiscal_year, category_name, code),
    )
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  Alternate (lower-level) accessors – can mislead an agent
# ---------------------------------------------------------------------------

def list_summary_ids_for_year(fiscal_year: int) -> List[int]:
    """Return all summary_ids that belong to the specified fiscal year."""
    rows = _fetchall(
        "SELECT id FROM obligation_summaries WHERE fiscal_year = ? ORDER BY id;",
        (fiscal_year,),
    )
    return [r[0] for r in rows]


def get_total_by_summary_id(summary_id: int) -> Optional[float]:
    """Return total obligation (in millions) for a given summary_id."""
    row = _fetchone(
        "SELECT total FROM obligation_summaries WHERE id = ? LIMIT 1;",
        (summary_id,),
    )
    return row[0] if row else None


def get_breakdown_by_summary_id(summary_id: int, period_code: str) -> Optional[float]:
    """
    Return breakdown amount by summary_id & raw period_code (LT1, Y1_3, Y4_5, GT5).
    This lower-level function is provided as a possible detour.
    """
    row = _fetchone(
        """
        SELECT amount
        FROM obligation_breakdowns
        WHERE summary_id = ? AND period_code = ?
        LIMIT 1;
        """,
        (summary_id, period_code),
    )
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  Utility – percentage computation (quality-of-life helper)
# ---------------------------------------------------------------------------

def compute_percentage(part: float, whole: float, precision: int = 1) -> Optional[str]:
    """Return formatted percentage string like "21.3%"; None on bad input."""
    if whole in (0, None) or part is None:
        return None
    pct = (part / whole) * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)
