import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Iterable, Tuple

"""
Augmented set of tools for querying the synthetic_finance.db database produced
by `synthetic_db_generator_augmented.py`.

The DB schema (recap)
=====================
1. debt_instruments
   • id               INTEGER  PK
   • description      TEXT
   • maturity_year    INTEGER
   • interest_type    TEXT      -- "floating" / "fixed" / etc.
   • coupon_or_spread TEXT      -- e.g. "LIBOR+0.45%" or "1.20%"
   • amount_millions  REAL

2. proceeds_summary
   • id               INTEGER  PK
   • proceeds_category TEXT
   • amount_millions   REAL

3. instrument_proceeds_link     -- many-to-many between tables above
   • instrument_id     INTEGER  (FK debt_instruments.id)
   • proceeds_id       INTEGER  (FK proceeds_summary.id)

The utilities below purposely expose *partial* pieces of information so that an
agent must combine them in more than one step to reach the answer.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal DB helpers (NOT exported)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Iterable[Any] = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def _fetch_one(query: str, params: Iterable[Any] = ()) -> Tuple:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_instruments_by_interest_type(interest_type: str) -> List[Dict[str, Any]]:
    """Return every debt instrument that matches the given interest_type.
    Example: interest_type="floating" will return all floating-rate notes.
    """
    rows = _fetch_all(
        """
        SELECT id, description, maturity_year, amount_millions
        FROM   debt_instruments
        WHERE  LOWER(interest_type) = LOWER(?)
        """,
        (interest_type,),
    )
    return [
        {
            "id": r[0],
            "description": r[1],
            "maturity_year": r[2],
            "amount_millions": r[3],
        }
        for r in rows
    ]


def filter_instruments_by_year(instruments: List[Dict[str, Any]], years: List[int]) -> List[Dict[str, Any]]:
    """Filter an already-retrieved list of instruments, keeping only those whose
    maturity_year is in *years*.
    This helper performs no DB look-ups, contributing to a multi-hop plan.
    """
    years_set = set(years)
    return [inst for inst in instruments if inst["maturity_year"] in years_set]


def sum_instrument_amounts(instruments: List[Dict[str, Any]]) -> float:
    """Sum the amount_millions fields for the supplied instruments list."""
    return round(sum(inst["amount_millions"] for inst in instruments), 2)


def get_proceeds_amount(category: str) -> float:
    """Return the *amount_millions* for the given proceeds category
    (e.g. "net proceeds", "gross proceeds"). Case-insensitive.
    """
    row = _fetch_one(
        "SELECT amount_millions FROM proceeds_summary WHERE LOWER(proceeds_category)=LOWER(?) LIMIT 1;",
        (category,),
    )
    if row is None:
        raise ValueError(f"Proceeds category '{category}' not found in database.")
    return float(row[0])


def get_instrument_ids_linked_to_proceeds(category: str) -> List[int]:
    """Return *instrument_id*s that are linked to the given proceeds category via
    the instrument_proceeds_link mapping table.
    This enables an agent to reason whether a particular instrument
    contributes to a certain proceeds bucket.
    """
    rows = _fetch_all(
        """
        SELECT il.instrument_id
        FROM   instrument_proceeds_link il
               JOIN proceeds_summary ps ON ps.id = il.proceeds_id
        WHERE  LOWER(ps.proceeds_category) = LOWER(?)
        """,
        (category,),
    )
    return [r[0] for r in rows]


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Utility wrapper: compute (part / whole * 100) and return string with %."""
    if whole == 0:
        raise ZeroDivisionError("Whole amount cannot be zero.")
    return f"{round(part / whole * 100, precision)}%"

# ---------------------------------------------------------------------------
# Distractor / supplementary helpers (may mislead a careless agent)
# ---------------------------------------------------------------------------

def list_random_instruments(limit: int = 5) -> List[Dict[str, Any]]:
    """Return *limit* random instruments from the debt_instruments table.
    Purely informational; not required for solving the task.
    """
    rows = _fetch_all(
        f"""
        SELECT id, description, maturity_year, amount_millions
        FROM   debt_instruments
        ORDER BY RANDOM() LIMIT {int(limit)};
        """
    )
    return [
        {
            "id": r[0],
            "description": r[1],
            "maturity_year": r[2],
            "amount_millions": r[3],
        }
        for r in rows
    ]


def list_available_proceeds_categories() -> List[str]:
    """Return all proceeds category names present in the database."""
    rows = _fetch_all("SELECT proceeds_category FROM proceeds_summary;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
__all__ = [
    "list_instruments_by_interest_type",
    "filter_instruments_by_year",
    "sum_instrument_amounts",
    "get_proceeds_amount",
    "get_instrument_ids_linked_to_proceeds",
    "calculate_percentage",
    # Distractors below
    "list_random_instruments",
    "list_available_proceeds_categories",
]