"""tools_augmented.py
=======================
A richer set of helper functions ("tools") that give *indirect* access to the
augmented synthetic database produced by `synthetic_db_generator_augmented.py`.

The tools are intentionally designed so that an agent needs to call more than
one of them to arrive at the correct answer.  Additional, irrelevant helpers
are included to increase the search space and make the environment harder.
"""

from typing import List, Tuple, Optional
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # default location


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a *read-only* SQLite connection to the synthetic finance DB."""
    path = db_path or _DB_PATH
    # URI mode lets us enforce read-only access
    return sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------

def list_all_entities(db_path: Optional[str] = None) -> List[str]:
    """Return the names of **all** legal entities in the database."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM entities ORDER BY name;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_consolidated_entity_ids(db_path: Optional[str] = None) -> List[int]:
    """Return a list of `entity_id` values that represent consolidated results."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT entity_id FROM entities WHERE is_consolidated = 1;")
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids


def get_entity_id_by_name(entity_name: str, db_path: Optional[str] = None) -> int:
    """Translate a human-readable entity name into its internal `entity_id`."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT entity_id FROM entities WHERE name = ?;", (entity_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Entity name '{entity_name}' not found in the database.")
    return int(row[0])


def get_year_end_unrecognized_tax_balance(entity_id: int, year: int, db_path: Optional[str] = None) -> int:
    """Return the balance (in millions USD) of unrecognized tax benefits for a given entity/year."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_dec_31_million
        FROM   unrecognized_tax_detail
        WHERE  entity_id = ? AND year = ?;
        """,
        (entity_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No balance found for entity_id={entity_id}, year={year}.")
    return int(row[0])


def calculate_difference(later_year_balance: int, earlier_year_balance: int) -> int:
    """Return `later_year_balance − earlier_year_balance` (net change in millions)."""
    return later_year_balance - earlier_year_balance

# ---------------------------------------------------------------------------
# Distractor / Irrelevant tools (can mislead an agent)
# ---------------------------------------------------------------------------

def get_segment_financials(segment_name: str, db_path: Optional[str] = None) -> Tuple[int, int]:
    """Retrieve revenue and operating income (in millions) for a business segment.

    This information is *not* required to answer our target question but is
    provided to widen the tool surface.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT revenue_million, operating_income_million FROM segments WHERE name = ?;",
        (segment_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found.")
    return int(row[0]), int(row[1])


def get_fx_rate(currency: str, year: int = 2016, db_path: Optional[str] = None) -> float:
    """Return the FX rate of a currency to USD for a given year (irrelevant)."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT rate_to_usd FROM fx_rates WHERE currency = ? AND year = ?;",
        (currency.upper(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"FX rate for {currency} in {year} not present.")
    return float(row[0])


# ---------------------------------------------------------------------------
# __all__ – names that smol-agents will automatically expose
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools needed for the correct reasoning chain
    "list_all_entities",
    "get_consolidated_entity_ids",
    "get_entity_id_by_name",
    "get_year_end_unrecognized_tax_balance",
    "calculate_difference",
    # Distractor helpers
    "get_segment_financials",
    "get_fx_rate",
]