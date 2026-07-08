"""tools_augmented.py

Augmented tool-set that operates on the normalised SQLite schema created by
*synthetic_db_generator_augmented.py*.

Each function is a *tool* that can be invoked by a reasoning agent.  No tool
exposes raw SQL – only small, purpose-specific helpers that must be combined to
arrive at the final answer.

Design goals
------------
1. Force multi-hop reasoning by splitting the required information across
   several granular tools (e.g. amount vs. amortisation period).
2. Introduce additional tools that look plausibly useful yet are *irrelevant*
   to the asked question, increasing the search space.

Environment
-----------
The SQLite database path is provided to the runtime via the environment
variable ``SYNTHETIC_DB_PATH``.  If absent, we fall back to the default name
used by the augmented DB generator (``synthetic_data_augmented.db``).
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Optional, Tuple

###############################################################################
# Internal helpers (NOT exposed as tools)                                     #
###############################################################################

_DB_ENV = "SYNTHETIC_DB_PATH"
_DEFAULT_DB = "synthetic_finance.db"


def _db_path() -> str:
    """Return concrete filesystem path of the SQLite database."""
    return os.getenv(_DB_ENV, _DEFAULT_DB)


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

###############################################################################
# Public TOOL functions                                                       #
###############################################################################

# ---------------------------------------------------------------------------
# 1. Category discovery & mapping                                             
# ---------------------------------------------------------------------------

def list_all_intangible_categories() -> List[str]:
    """Return *all* distinct intangible category names available in the DB."""
    rows = _fetch_all("SELECT category_name FROM intangible_categories ORDER BY category_name;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a human-readable ``category_name`` into its internal ID."""
    row = _fetch_one(
        "SELECT category_id FROM intangible_categories WHERE category_name = ?;",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Unknown category: {category_name}")
    return int(row[0])

# ---------------------------------------------------------------------------
# 2. Acquisition-level exploration (mostly distractors)                       
# ---------------------------------------------------------------------------

def list_all_acquisitions() -> List[str]:
    """Return acquisition identifiers present in the database."""
    rows = _fetch_all("SELECT acquisition_id FROM acquisitions ORDER BY acquisition_id;")
    return [r[0] for r in rows]


def get_total_amount_for_acquisition(acquisition_id: str) -> float:
    """Sum of *all* intangible amounts (USD millions) for the given acquisition.

    Note: mix of useful & irrelevant data – not required for the asked task.
    """
    row = _fetch_one(
        "SELECT SUM(amount_million) FROM intangibles WHERE acquisition_id = ?;",
        (acquisition_id,),
    )
    return float(row[0]) if row and row[0] is not None else 0.0

# ---------------------------------------------------------------------------
# 3. Category-specific financial metrics                                      
# ---------------------------------------------------------------------------

def get_total_amount_for_category(category_name: str) -> float:
    """Return aggregate *amount_million* across *all acquisitions* for category."""
    cat_id = get_category_id(category_name)
    row = _fetch_one(
        "SELECT SUM(amount_million) FROM intangibles WHERE category_id = ?;",
        (cat_id,),
    )
    return float(row[0]) if row and row[0] is not None else 0.0


def get_all_amortisation_periods_for_category(category_name: str) -> List[int]:
    """Return list of distinct amortisation periods (in years) found for category."""
    cat_id = get_category_id(category_name)
    rows = _fetch_all(
        "SELECT DISTINCT years FROM intangibles WHERE category_id = ? ORDER BY years;",
        (cat_id,),
    )
    return [int(r[0]) for r in rows]


def get_max_amortisation_period_for_category(category_name: str) -> int:
    """Return the *longest* amortisation period applicable to the category."""
    periods = get_all_amortisation_periods_for_category(category_name)
    return max(periods) if periods else 0

# ---------------------------------------------------------------------------
# 4. Distractor tools (may lead agents astray)                                
# ---------------------------------------------------------------------------

def get_average_period_for_category(category_name: str) -> float:
    """Return the *average* (mean) amortisation period for the category.

    Irrelevant for answering the actual question (which requires *maximum*).
    """
    cat_id = get_category_id(category_name)
    row = _fetch_one(
        "SELECT AVG(years) FROM intangibles WHERE category_id = ?;",
        (cat_id,),
    )
    return float(row[0]) if row and row[0] is not None else 0.0


def list_intangibles_for_category(category_name: str) -> List[Dict]:
    """Return raw records (one per intangible) – low-level, verbose helper."""
    cat_id = get_category_id(category_name)
    rows = _fetch_all(
        """
        SELECT acquisition_id, amount_million, years
        FROM intangibles
        WHERE category_id = ?
        ORDER BY acquisition_id;
        """,
        (cat_id,),
    )
    return [
        {
            "acquisition_id": acq,
            "amount_million": float(amount),
            "years": int(years),
        }
        for (acq, amount, years) in rows
    ]

###############################################################################
# End of file                                                                 #
###############################################################################