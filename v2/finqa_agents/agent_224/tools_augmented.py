"""tools_augmented.py

A richer toolset that works with the *augmented* synthetic_finance.db.
Each tool is an intentionally small, single–responsibility helper so that
an agent will usually have to chain multiple tools to compute anything
non-trivial.  Only a subset of them is necessary for the correct plan –
several others are present as potential distractions.

Schema summary (see synthetic_db_generator_augmented.py):
---------------------------------------------------------------------
share_classes( share_class_id PK, share_class_name UNIQUE )
authorized_shares( fiscal_year, share_class_id FK, category, shares )
treasury_activity( activity_id PK, fiscal_year, activity_type, share_class_id FK, shares_affected, notes )
legacy  – equity_compensation( … )   ← kept purely as decoy

The target question requires two atomic facts:
  • authorised_shares for the *common* share-class in 2011, category
    "equity_compensation_future_issuance"  → 35,304,422
  • shares_affected for treasury_activity in 2011, type
    "stock_option_exercise", *common* class  → 731,336 (positive value)

Computing the desired percentage therefore needs at least three hops:
  1. resolve the share_class_id for the word "common";
  2. pull the authorised share figure using that ID;
  3. pull the treasury-issued shares for the same ID + activity type;
  4. do the math (performed by the plan, not a tool).

Below we expose granular tools to facilitate – but not over-simplify –
that process.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, List

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Helper – thin DB wrappers (not exposed as tools)
###############################################################################

def _fetch_one(query: str, params: tuple) -> Optional[int]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools
###############################################################################

# -----------------------------------------------------------
# 1. Discovery / enumeration helpers
# -----------------------------------------------------------

def list_share_classes() -> List[str]:
    """Return all distinct share-class names (e.g., ["common", "preferred"])."""
    rows = _fetch_all("SELECT share_class_name FROM share_classes ORDER BY share_class_name;")
    return [r[0] for r in rows]


def get_share_class_id_by_name(name: str) -> Optional[int]:
    """Translate a human-readable share class name into its numeric ID."""
    return _fetch_one(
        "SELECT share_class_id FROM share_classes WHERE share_class_name = ?;",
        (name.lower(),),
    )


# -----------------------------------------------------------
# 2. Authorised-shares related
# -----------------------------------------------------------

def list_authorized_share_categories() -> List[str]:
    """Enumerate every distinct `category` found in authorised_shares."""
    rows = _fetch_all("SELECT DISTINCT category FROM authorized_shares ORDER BY category;")
    return [r[0] for r in rows]


def get_authorized_shares(fiscal_year: int, share_class_id: int, category: str) -> Optional[int]:
    """Return the authorised-share figure for the specified triplet (year, class, category).
    If the row does not exist, returns None.
    """
    return _fetch_one(
        """
        SELECT shares FROM authorized_shares
         WHERE fiscal_year = ? AND share_class_id = ? AND category = ?;
        """,
        (fiscal_year, share_class_id, category),
    )


# -----------------------------------------------------------
# 3. Treasury-activity related
# -----------------------------------------------------------

def list_treasury_activity_types() -> List[str]:
    """Return distinct activity_type values present in treasury_activity."""
    rows = _fetch_all("SELECT DISTINCT activity_type FROM treasury_activity ORDER BY activity_type;")
    return [r[0] for r in rows]


def get_treasury_activity_shares(fiscal_year: int, share_class_id: int, activity_type: str) -> Optional[int]:
    """Sum `shares_affected` for the given filters.

    The function *sums* in case multiple rows exist (there can be more than
    one option-exercise batch).  If no rows match, returns None.
    """
    value = _fetch_one(
        """
        SELECT COALESCE(SUM(shares_affected), 0)
          FROM treasury_activity
         WHERE fiscal_year = ?
           AND share_class_id = ?
           AND activity_type = ?;
        """,
        (fiscal_year, share_class_id, activity_type),
    )
    # If the sum is 0 *and* there were no rows, treat it as None.
    return None if value is None else int(value)


# -----------------------------------------------------------
# 4. Legacy / decoy helpers  –  *not* needed for correct answer
# -----------------------------------------------------------

def get_legacy_total_authorized_shares(fiscal_year: int) -> Optional[int]:
    """Fetch `total_authorized_shares` from the obsolete equity_compensation table.
    WARNING: these figures may *not* be authoritative.
    """
    return _fetch_one(
        "SELECT total_authorized_shares FROM equity_compensation WHERE fiscal_year = ?;",
        (fiscal_year,),
    )


def get_legacy_treasury_issued_shares(fiscal_year: int) -> Optional[int]:
    """Fetch `shares_issued_from_treasury` from the obsolete equity_compensation table."""
    return _fetch_one(
        "SELECT shares_issued_from_treasury FROM equity_compensation WHERE fiscal_year = ?;",
        (fiscal_year,),
    )

