import sqlite3
from typing import List, Optional

"""
Tools (augmented version)
========================
Each tool is a thin, well-named Python function that hides the SQL layer from
an LLM agent.  The tools operate on the *augmented* database produced by
`synthetic_db_generator_augmented.py`.

The schema recap (only the parts relevant to these tools):
------------------------------------------------------------------
obligation_categories (id, code, description)
obligation_schedules  (id, category_id, year, amount_million, currency)
regions                (id, name)                       -- NOISE
obligation_region_map  (obligation_id, region_id)       -- NOISE

Key design idea for multi-hop reasoning
------------------------------------------------------------------
• Human-readable labels such as "purchase_obligations" do *not* appear directly
  in the `obligation_schedules` table.  Instead, the agent must first resolve
  the text description ➜ category *code* using one tool, and only then fetch
  the numeric amount with another tool.

• The same holds for the total (code "TOT").  This forces at least two logical
  hops to reach each datum that matters for the percentage calculation.

• Additional region-related tools are provided as distractions; they can be
  safely ignored by a correct solution but may lure a naive agent off-track.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Run a SQL query expected to return a single value (or None)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_category_code(description: str) -> Optional[str]:
    """Return the *code* that corresponds to a human-readable obligation type.

    Matching is case-insensitive and ignores underscores vs. spaces.

    Example
    -------
    >>> get_category_code("purchase_obligations")
    'PUR'
    """
    norm = description.lower().replace(" ", "_")
    query = """
        SELECT code
        FROM obligation_categories
        WHERE LOWER(REPLACE(description, ' ', '_')) = ?
        LIMIT 1;
    """
    return _fetch_single_value(query, (norm,))

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_obligation_amount_by_code(code: str, year: int) -> Optional[float]:
    """Return the amount (in millions USD) for the given category *code* and year."""
    query = """
        SELECT os.amount_million
        FROM obligation_schedules os
        JOIN obligation_categories oc ON oc.id = os.category_id
        WHERE oc.code = ? AND os.year = ?
        LIMIT 1;
    """
    return _fetch_single_value(query, (code, year))

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def list_available_category_codes() -> List[str]:
    """List all obligation category codes present in the database (noise/utility)."""
    rows = _fetch_all("SELECT code FROM obligation_categories ORDER BY code;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 4  (convenience, but still two-hop if description is used)
# ---------------------------------------------------------------------------

def get_total_contractual_obligations(year: int) -> Optional[float]:
    """Return the *total* contractual obligations (category code 'TOT') for `year`."""
    return get_obligation_amount_by_code("TOT", year)

# ---------------------------------------------------------------------------
# TOOL 5  (region-related – pure distraction)
# ---------------------------------------------------------------------------

def list_regions_for_category(code: str, year: int) -> List[str]:
    """Return names of regions that have an entry for the specified category & year.

    This data is irrelevant for the main question and serves as a potential
    distraction for the agent.
    """
    query = """
        SELECT DISTINCT r.name
        FROM obligation_schedules os
        JOIN obligation_categories oc ON oc.id = os.category_id
        JOIN obligation_region_map orm ON orm.obligation_id = os.id
        JOIN regions r ON r.id = orm.region_id
        WHERE oc.code = ? AND os.year = ?
        ORDER BY r.name;
    """
    rows = _fetch_all(query, (code, year))
    return [r[0] for r in rows]
