import sqlite3
from pathlib import Path
from typing import List, Optional

# Location of the database created by `synthetic_db_generator_augmented.py`
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# INTERNAL HELPERS – NOT EXPOSED AS TOOLS                                    #
###############################################################################

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "The sqlite database 'synthetic_finance.db' was not found. "
            "Run synthetic_db_generator_augmented.py first."
        )


def _fetch_one(query: str, params: tuple) -> Optional[sqlite3.Row]:
    """Run *query* with *params* and return a single sqlite3.Row or None."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Run *query* and return a list of sqlite3.Row objects."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# PUBLIC TOOLS AVAILABLE TO THE AGENT                                        #
###############################################################################


def fetch_entity_id(entity_name: str) -> int:
    """
    Return the internal `entity_id` for the given entity *name* (case-insensitive).

    Parameters
    ----------
    entity_name : str
        Official company name as it appears in disclosures. Not case-sensitive.

    Returns
    -------
    int
        The primary-key identifier in the `entities` table.
    """
    row = _fetch_one(
        """
        SELECT entity_id FROM entities WHERE LOWER(name) = LOWER(?)
        """,
        (entity_name,),
    )
    if row is None:
        raise ValueError(f"Unknown entity '{entity_name}'.")
    return row["entity_id"]


def fetch_cumulative_return_for_entity(entity_id: int, year: int) -> float:
    """
    Retrieve the *cumulative* shareholder return (base 100) for a specific entity
    and year.

    This queries the `yearly_returns` table where `owner_type = 'entity'`.
    """
    row = _fetch_one(
        """
        SELECT cum_value FROM yearly_returns
        WHERE owner_type = 'entity' AND owner_id = ? AND year = ?
        """,
        (entity_id, year),
    )
    if row is None:
        raise ValueError(
            f"No yearly return recorded for entity_id={entity_id} in year {year}."
        )
    return row["cum_value"]


def compute_roi(initial_value: float, final_value: float) -> float:
    """Compute ROI percentage ((final−initial)/initial·100)."""
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when computing ROI.")
    return (final_value - initial_value) / initial_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Return *value* rounded and suffixed with the percent sign (e.g., "-45.0%")."""
    return f"{round(value, decimals)}%"

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – not strictly required for the answer
# ---------------------------------------------------------------------------

def list_entities_in_sector(sector: str) -> List[str]:
    """Return all entity names that belong to a given *sector* (case-insensitive)."""
    rows = _fetch_all(
        """
        SELECT name FROM entities WHERE LOWER(sector) = LOWER(?) ORDER BY name
        """,
        (sector,),
    )
    return [row["name"] for row in rows]


def fetch_benchmark_id(benchmark_name: str) -> int:
    """Return the `benchmark_id` for a benchmark by name (case-insensitive)."""
    row = _fetch_one(
        """
        SELECT benchmark_id FROM benchmarks WHERE LOWER(name) = LOWER(?)
        """,
        (benchmark_name,),
    )
    if row is None:
        raise ValueError(f"Benchmark '{benchmark_name}' not found.")
    return row["benchmark_id"]


def fetch_cumulative_return_for_benchmark(benchmark_id: int, year: int) -> float:
    """Return the cumulative value for a benchmark in the requested year."""
    row = _fetch_one(
        """
        SELECT cum_value FROM yearly_returns
        WHERE owner_type = 'benchmark' AND owner_id = ? AND year = ?
        """,
        (benchmark_id, year),
    )
    if row is None:
        raise ValueError(
            f"No return figure for benchmark_id={benchmark_id} in year {year}."
        )
    return row["cum_value"]
