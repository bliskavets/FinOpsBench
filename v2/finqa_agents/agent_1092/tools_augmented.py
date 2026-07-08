import sqlite3
from typing import List, Tuple, Union, Optional

"""
tools_augmented.py
------------------
This module exposes **higher-level helper functions ("tools")** that an agent
can call.  All tools operate on the **augmented** SQLite database produced by
`synthetic_db_generator_augmented.py`.

The design philosophy is to require *multiple* hops to obtain the final answer.
Therefore, no single tool can directly yield the numeric result asked in the
question.  Instead, an agent must:

1. Discover the internal identifier (id) of the liability called
   "Asset Retirement Obligation" (ARO).
2. Retrieve the year-end balances (in *millions* of USD) for 2002 and 2003 by
   using that identifier.
3. Compute the change (2003 − 2002).
4. Convert the delta from "millions of USD" into **absolute** dollars using the
   unit multiplier tool.

Several *distractor* tools are provided that look useful but are **not
necessary** to compute the answer.  They are included to increase the search
space that an autonomous agent must explore.
"""

DB_PATH: str = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
#                      ─── INTERNAL LOW-LEVEL HELPERS ───
# ---------------------------------------------------------------------------


def _connect():
    """Create a new SQLite connection (caller must close)."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
#                             PUBLIC TOOLS
# ---------------------------------------------------------------------------


def list_all_liability_types() -> List[Tuple[int, str]]:
    """Return *all* liability types that exist in the system.

    Output format: List of tuples ``(id, name)``.
    This is mostly a discovery tool.  It can help an agent enumerate the
    available liabilities before zeroing-in on the right one.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM liability_types ORDER BY id;")
    rows = cur.fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows]


def get_liability_type_id(liability_name: str) -> Optional[int]:
    """Return the *id* for a liability whose name matches (case-insensitive).

    If the name is not found, ``None`` is returned.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id FROM liability_types
        WHERE lower(name) = lower(?)
        LIMIT 1;
        """,
        (liability_name.strip(),),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def fetch_liability_balance_million(liability_type_id: int, year: int) -> Optional[float]:
    """Fetch the 31-Dec balance (in **millions USD**) for a given liability id & year.

    Returns ``None`` if no row exists.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_million
        FROM liability_balances
        WHERE liability_type_id = ? AND year = ?
        LIMIT 1;
        """,
        (liability_type_id, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_unit_multiplier(unit: str) -> Optional[float]:
    """Return the numeric multiplier associated with a unit label.

    Examples
    --------
    >>> get_unit_multiplier("million_usd")
    1000000
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT multiplier FROM unit_multipliers WHERE unit = ? LIMIT 1;",
        (unit,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ────────────────────────────────────────────────────────────────────────────
#                    Generic arithmetic helper tools
# ────────────────────────────────────────────────────────────────────────────


def subtract_numbers(value_later: Union[int, float], value_earlier: Union[int, float]) -> float:
    """Compute ``value_later − value_earlier`` (kept in same units)."""
    return float(value_later) - float(value_earlier)


def multiply_numbers(value: Union[int, float], multiplier: Union[int, float]) -> float:
    """Return the product ``value × multiplier``.

    Note: returning *float* maintains numeric generality.  The caller can cast
    to ``int`` when an integral amount is expected.
    """
    return float(value) * float(multiplier)


# ---------------------------------------------------------------------------
#                           DISTRACTOR TOOLS
# ---------------------------------------------------------------------------


def get_liability_note(liability_type_id: int) -> str:
    """Return an *arbitrary* narrative note for the selected liability.

    This information is **not** required for computing numeric deltas but is
    provided to add breadth to the toolset.  Only one note (the first one
    found) is returned.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT note_text FROM liability_notes WHERE liability_type_id = ? LIMIT 1;",
        (liability_type_id,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else ""
