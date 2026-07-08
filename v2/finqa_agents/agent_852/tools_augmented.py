"""
tools_augmented.py
-------------------
A richer toolset built on top of the *augmented* synthetic database.  Each
function is designed as an independent tool that an agent can invoke.  The
answer to the target question can be reached through the following multi-hop
sequence:

1. fetch_category_id_by_code("AFS") and fetch_category_id_by_code("HTM")
2. fetch_yearly_amount(year, category_id) – returns a tuple *(amount, unit)*
3. convert_to_millions(amount, unit) – normalises the figure to **millions
   of USD** so that numbers can be compared on the same scale
4. is_first_number_greater(value1, value2)

Along the way the agent is free to call additional helper tools that may or
may not be useful, thereby increasing the reasoning space.
"""

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper: open a **read-only** connection
# ---------------------------------------------------------------------------

def _connect(db_path: str = _DB_PATH_DEFAULT) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOL 1 – Metadata
# ---------------------------------------------------------------------------

def list_all_categories(db_path: str = _DB_PATH_DEFAULT) -> List[str]:
    """Return a list with the *codes* of every security category present in
    the database (e.g., ["AFS", "HTM", "TRD"]).  Primarily a discovery tool.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT code FROM categories ORDER BY code;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 2 – Category lookup
# ---------------------------------------------------------------------------

def fetch_category_id_by_code(code: str, db_path: str = _DB_PATH_DEFAULT) -> Optional[int]:
    """Given a *code* such as "AFS" or "HTM", return its internal
    *category_id*.  Returns ``None`` if the code is unknown.
    """
    code = code.upper().strip()
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT category_id FROM categories WHERE code = ?;", (code,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 3 – Retrieve yearly amount (raw)
# ---------------------------------------------------------------------------

def fetch_yearly_amount(year: int, category_id: int, db_path: str = _DB_PATH_DEFAULT) -> Optional[Tuple[int, str]]:
    """Return a tuple *(amount, unit)* for the given *year* and *category_id*.

    The *amount* is stored as an **integer** and its magnitude is specified by
    *unit* (e.g., "USD_thousands" or "USD_millions").  If no record exists the
    tool returns ``None``.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount, unit
            FROM yearly_amounts
            WHERE year = ? AND category_id = ?
            """,
            (year, category_id),
        )
        row = cur.fetchone()
        return (row[0], row[1]) if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 4 – Unit conversion support
# ---------------------------------------------------------------------------

def get_unit_multiplier(unit: str, db_path: str = _DB_PATH_DEFAULT) -> Optional[int]:
    """Return the multiplier that converts the stored *unit* into **USD**.
    For instance, "USD_thousands" → 1000.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT multiplier FROM units_conversion WHERE unit = ?;", (unit,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 5 – High-level conversion helper
# ---------------------------------------------------------------------------

def convert_to_millions(amount: int, unit: str, db_path: str = _DB_PATH_DEFAULT) -> float:
    """Convert a raw *amount* tagged with *unit* into **millions** of USD.

    Example: (219_345_000, "USD_thousands") → 219_345.0
    """
    multiplier = get_unit_multiplier(unit, db_path)
    if multiplier is None:
        raise ValueError(f"Unknown unit '{unit}' – cannot convert.")

    # Step 1: bring to plain USD
    usd_val = amount * multiplier

    # Step 2: scale to millions
    millions_val = usd_val / 1_000_000
    return millions_val

# ---------------------------------------------------------------------------
# TOOL 6 – Generic numeric comparison
# ---------------------------------------------------------------------------

def is_first_number_greater(value1: float, value2: float) -> bool:
    """Utility comparison: return *True* if *value1* > *value2*."""
    return value1 > value2

# ---------------------------------------------------------------------------
# TOOL 7 – Distraction: list years for a given category (not needed)
# ---------------------------------------------------------------------------

def list_years_for_category(code: str, db_path: str = _DB_PATH_DEFAULT) -> List[int]:
    """Return every year for which an entry exists for the given category *code*.
    This tool is *not* essential for the core question but may appear useful.
    """
    cat_id = fetch_category_id_by_code(code, db_path)
    if cat_id is None:
        return []
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM yearly_amounts WHERE category_id = ? ORDER BY year;", (cat_id,))
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()