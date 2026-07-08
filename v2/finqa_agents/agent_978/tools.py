import sqlite3
from pathlib import Path
from functools import lru_cache

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the synthetic finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} not found. Make sure to run synthetic_db_generator.py first."
        )
    # We open the DB in read-only mode to avoid unintended writes by the agent.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_entity_obligations(entity: str, year: int) -> float:
    """Return the subsidiary-trust obligations (in millions USD) for the given entity and year.

    Parameters
    ----------
    entity : str
        One of the row labels in the source table, e.g. "bank", "non-bank",
        "parent company", or "total" (case-insensitive).
    year : int
        Calendar year. Use 9999 to represent the markdown column "thereafter".

    Returns
    -------
    float
        Obligations amount expressed in millions of U.S. dollars. If the pair
        (entity, year) does not exist in the database, the function raises
        a ValueError.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT amount_millions
          FROM obligations
         WHERE lower(entity) = lower(?) AND year = ?;
        """,
        (entity, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for entity='{entity}', year={year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_total_obligations(year: int) -> float:
    """Return the TOTAL subsidiary-trust obligations for the specified year.

    This is a convenience wrapper around `get_entity_obligations` with the
    entity hard-coded to "total".
    """
    return get_entity_obligations("total", year)

# ---------------------------------------------------------------------------
# TOOL 3 (auxiliary)
# ---------------------------------------------------------------------------

def list_entities() -> list:
    """Return a list of all entity labels present in the obligations table."""
    conn = _get_connection()
    cur = conn.execute("SELECT DISTINCT entity FROM obligations ORDER BY entity COLLATE NOCASE;")
    return [row[0] for row in cur.fetchall()]