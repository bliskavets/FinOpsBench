import sqlite3
from pathlib import Path

"""
Augmented toolset for interacting with the synthetic_finance.db produced by
synthetic_db_generator_augmented.py (STEP-6).

The tools are intentionally designed so that an agent needs to chain several of
them to reach the final answer.  Direct "one-shot" access is **not** provided.

Principal (useful) tools for the task
====================================
1. lookup_entity_id(entity_name)          → int
2. get_cumulative_return_by_id(entity_id, as_of_date) → float
3. compute_difference(value_1, value_2)   → float
4. format_as_percentage(number)           → str

Additional (distractor) tools
=============================
• list_entities_by_category(category)
• get_entity_category(entity_name)
• get_sector_description(entity_name)
"""

# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Have you run the generator?"
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Core tools (needed for the correct multi-hop plan)
# ---------------------------------------------------------------------------

def lookup_entity_id(entity_name: str) -> int:
    """Return the internal *entity_id* that matches *entity_name* (case-insensitive)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM entities WHERE LOWER(name) = LOWER(?)", (entity_name,)  # noqa: E501
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Entity '{entity_name}' not found in database.")
    return int(row[0])


def get_cumulative_return_by_id(entity_id: int, as_of_date: str) -> float:
    """Retrieve cumulative return for the given *entity_id* at *as_of_date*."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cum_return
        FROM cumulative_returns
        WHERE entity_id = ? AND report_date = ?
        """,
        (entity_id, as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cumulative return for entity_id={entity_id} on {as_of_date}."
        )
    return float(row[0])


def compute_difference(value_1: float, value_2: float) -> float:
    """Compute *value_1 – value_2* and round to two decimals."""
    return round(value_1 - value_2, 2)


def format_as_percentage(number: float) -> str:
    """Format *number* with two-decimals followed by the % sign (keeps sign)."""
    return f"{number:.2f}%"

# ---------------------------------------------------------------------------
# Distraction / supplementary tools -----------------------------------------
# ---------------------------------------------------------------------------

def list_entities_by_category(category: str):
    """Return a list of entity names that belong to *category* ('Company' / 'Index')."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM entities WHERE category = ? ORDER BY name", (category,)
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_entity_category(entity_name: str) -> str:
    """Return the category ('Company' or 'Index') for *entity_name*."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT category FROM entities WHERE LOWER(name) = LOWER(?)", (entity_name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown entity: {entity_name}")
    return row[0]


def get_sector_description(entity_name: str) -> str:
    """Return the textual sector description for *entity_name* (likely irrelevant)."""
    conn = _get_conn()
    cur = conn.cursor()
    # 1) obtain sector code stored in entities.sector
    cur.execute(
        "SELECT sector FROM entities WHERE LOWER(name) = LOWER(?)", (entity_name,)
    )
    row = cur.fetchone()
    if row is None or row[0] is None:
        conn.close()
        raise ValueError(f"Sector not available for {entity_name}")
    sector_code = row[0]

    # 2) translate sector code to description
    cur.execute(
        "SELECT description FROM sectors WHERE sector_code = ?", (sector_code,)
    )
    row2 = cur.fetchone()
    conn.close()
    return row2[0] if row2 else "Unknown"