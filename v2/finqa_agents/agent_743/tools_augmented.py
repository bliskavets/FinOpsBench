import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Tools for interacting with the *augmented* synthetic_finance.db created in
# step-5.  The helper functions deliberately expose only small, domain-oriented
# pieces of information so that an agent has to chain multiple calls to reach
# the final answer.  No SQL is ever exposed to the outside world.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # The default path used by the generator


# ----------------------------  Internal helpers  ---------------------------


def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Internal: obtain a read-only SQLite connection."""
    # A normal connection is enough because the agent never receives the raw
    # connection object — only the returned, *already-processed* Python data
    # structures.
    return sqlite3.connect(db_path)


# -----------------------------  Public Tools  ------------------------------
# Each function below is a *tool* that can be invoked by an LLM agent.
# ---------------------------------------------------------------------------

def list_all_aliases() -> List[str]:
    """Return every alias string recognised for any market index."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT alias FROM index_alias ORDER BY alias")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_index_id_from_alias(alias: str) -> Optional[int]:
    """Resolve a human-friendly alias (e.g. "KBW Bank Index") to the canonical
    numeric `index_id` used internally.  Returns `None` if the alias is
    unknown.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT index_id FROM index_alias WHERE alias = ? COLLATE NOCASE
            """,
            (alias,),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def get_canonical_name(index_id: int) -> str:
    """Given an `index_id`, return its canonical database name
    (e.g. "kbw_bank_index").  Raises if the `index_id` does not exist.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM indices WHERE id = ?", (index_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No index with id={index_id} exists.")
        return row[0]
    finally:
        conn.close()


def get_years_for_index_id(index_id: int) -> List[int]:
    """Return the list of calendar years for which yearly performance data is
    available for the specified `index_id`.  The list is sorted ascending.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM yearly_performance
            WHERE index_id = ? ORDER BY year
            """,
            (index_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_yearly_value(index_id: int, year: int) -> float:
    """Return the *cumulative total return* value for a given `index_id` and
    `year`.  If the combination is missing an entry a `ValueError` is raised.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM yearly_performance
            WHERE index_id = ? AND year = ?
            """,
            (index_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No yearly figure found for index_id={index_id} in {year}."
            )
        return float(row[0])
    finally:
        conn.close()


def get_quarterly_value(index_id: int, year: int, quarter: int) -> float:
    """Return the *quarterly* return figure for the specified `index_id`/year/
    quarter.  This tool is **not** required to solve the question but is
    provided to increase the search space and potential distractions for an
    agent.
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be one of 1, 2, 3, or 4.")

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM quarterly_performance
            WHERE index_id = ? AND year = ? AND quarter = ?
            """,
            (index_id, year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No quarterly figure found for index_id={index_id}, year={year}, Q{quarter}."
            )
        return float(row[0])
    finally:
        conn.close()


def list_indices_by_category(category: str) -> List[Tuple[int, str]]:
    """Return a list of (index_id, name) tuples for indices belonging to a
    given category (e.g. "financial", "broad_market").  This is another
    optional helper that can mislead an inattentive agent.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT id, name FROM indices WHERE category = ? ORDER BY name""",
            (category,),
        )
        return [(row[0], row[1]) for row in cur.fetchall()]
    finally:
        conn.close()