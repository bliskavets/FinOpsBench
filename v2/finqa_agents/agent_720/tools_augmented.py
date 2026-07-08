import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
A richer toolset that operates on the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.  The schema is intentionally more
normalized and contains plenty of noisy tables/rows.  These tools expose only
high-level, read-only functions that an autonomous agent can call.  Some tools
are genuinely useful for the target task, whereas others provide tempting but
ultimately irrelevant information (decoys).

Useful tools (needed to answer the question, but require multiple hops):
    1. get_asset_class_id(name)
    2. get_year_id(year)
    3. get_yearly_amount(asset_class_id, year_id)

Support / helper tools (may be helpful but not strictly required):
    4. list_asset_classes(top_level_category=None)
    5. list_calendar_years()
    6. conservative_average(values)

Distractor tools (do **not** help with the final answer):
    7. get_quarterly_amount(asset_class_id, year, quarter)
    8. list_top_level_categories()
    9. random_motivational_finance_quote()

Agents must figure out which calls advance them towards solving the problem.
"""

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed to the agent)                               #
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # immutable=1 opens the DB in read-only mode which is safer inside shared
    # evaluation sandboxes.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


def _fetchone(query: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
    with _get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    with _get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Core toolset                                                               #
# ---------------------------------------------------------------------------

def list_top_level_categories() -> List[str]:
    """Return all distinct *top-level* asset categories (noise generating).

    Example output
    --------------
    >>> list_top_level_categories()
    ['alternative', 'liquidity', 'long-term', 'summary']
    """
    rows = _fetchall("SELECT DISTINCT top_level_category FROM asset_classes")
    return sorted(row[0] for row in rows)


def list_asset_classes(top_level_category: str = None) -> List[str]:
    """List asset-class names.  Optionally filter by a top-level category."""
    if top_level_category is None:
        rows = _fetchall("SELECT name FROM asset_classes")
    else:
        rows = _fetchall(
            "SELECT name FROM asset_classes WHERE top_level_category = ?",
            (top_level_category,),
        )
    return sorted(row[0] for row in rows)


def list_calendar_years() -> List[int]:
    """Return all calendar years present in the DB (ascending order)."""
    rows = _fetchall("SELECT calendar_year FROM years")
    return sorted(row[0] for row in rows)


def get_asset_class_id(asset_name: str) -> int:
    """Translate an *asset class name* to its surrogate DB id.

    Parameters
    ----------
    asset_name : str
        Exact name of the asset class (case-insensitive match is accepted).

    Returns
    -------
    int
        The internal `asset_classes.id` corresponding to the supplied name.
    """
    row = _fetchone(
        "SELECT id FROM asset_classes WHERE lower(name) = lower(?)", (asset_name,)
    )
    if row is None:
        raise ValueError(f"Asset class '{asset_name}' not found in database.")
    return int(row[0])


def get_year_id(year: int) -> int:
    """Translate a calendar year (e.g., 2017) to its surrogate DB id."""
    row = _fetchone(
        "SELECT id FROM years WHERE calendar_year = ?", (year,)
    )
    if row is None:
        raise ValueError(f"Year {year} not present in database.")
    return int(row[0])


def get_yearly_amount(asset_class_id: int, year_id: int) -> float:
    """Retrieve the A.U.S. amount (in billions) for a given (asset, year) pair."""
    row = _fetchone(
        """
        SELECT amount_billion
        FROM yearly_asset_values
        WHERE asset_class_id = ? AND year_id = ?
        """,
        (asset_class_id, year_id),
    )
    if row is None:
        raise ValueError(
            "No yearly amount for asset_class_id=%s and year_id=%s" % (asset_class_id, year_id)
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Additional / distractor tools                                              #
# ---------------------------------------------------------------------------

def get_quarterly_amount(asset_class_id: int, year: int, quarter: int) -> float:
    """Return quarterly amount (billions). *Irrelevant for the main task.*"""
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be 1–4 inclusive.")
    row = _fetchone(
        """
        SELECT amount_billion
        FROM quarterly_asset_values
        WHERE asset_class_id = ? AND year = ? AND quarter = ?
        """,
        (asset_class_id, year, quarter),
    )
    if row is None:
        raise ValueError("Quarterly data point unavailable (distractor table).")
    return float(row[0])


def conservative_average(values: List[float]) -> int:
    """Goldman-style conservative rounding: if arithmetic mean is an integer,
    subtract one; else, round to nearest integer."""
    avg = sum(values) / len(values)
    if abs(avg - int(avg)) < 1e-12:
        return int(avg) - 1
    return round(avg)


def random_motivational_finance_quote() -> str:
    """Return an innocuous finance quote — purely to distract agents."""
    import random

    QUOTES = [
        "Risk comes from not knowing what you're doing. — Warren Buffett",
        "Price is what you pay. Value is what you get. — Warren Buffett",
        "Know what you own, and know why you own it. — Peter Lynch",
        "Compound interest is the eighth wonder of the world. — Einstein (apocryphal)",
    ]
    return random.choice(QUOTES)
