import sqlite3
from typing import List, Tuple

"""
tools_augmented.py
------------------
Higher-level, read-only helper functions that an agent can call while solving
any task related to the *augmented* synthetic_finance.db schema produced by
`synthetic_db_generator_augmented.py`.

Schema recap (important tables only):
    metrics(metric_code TEXT PRIMARY KEY,
            description TEXT,
            unit        TEXT)

    yearly_metric_values(metric_code TEXT,
                         year        INTEGER,
                         value       REAL,
                         PRIMARY KEY(metric_code, year))

The ground-truth figures that matter for the current question live in
`yearly_metric_values` under the metric_code "REMARKETING_SUPPORT" for the
years 2012 and 2013.  These tools, however, intentionally *do not* expose that
fact directly – the agent must discover the right `metric_code`, obtain the two
values, and finally compute the absolute difference.

A few helper APIs are also offered that can easily lead an incautious agent
astray (e.g. descriptions mentioning other liquidity facilities, capital
ratios, etc.).  Nothing here gives the answer in a single call; at least two
hops are required and typically more if the agent elects to "search" the metric
catalogue first.
"""

__all__ = [
    "list_all_metric_codes",
    "get_metric_metadata",
    "search_metrics_by_keyword",
    "get_metric_value",
    "compute_absolute_difference",
]

_DB_FILE: str = "synthetic_finance.db"  # default path; can be overridden per call


# ---------------------------------------------------------------------------
# low-level DB helpers (internal use only)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = (), db_path: str = _DB_FILE) -> List[Tuple]:
    """Utility wrapper that executes a read-only SELECT and returns all rows."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tool APIs
# ---------------------------------------------------------------------------

def list_all_metric_codes(db_path: str = _DB_FILE) -> List[str]:
    """Return *all* metric_code strings contained in the `metrics` table.

    This is intentionally noisy; the caller must decide which metric is
    relevant for its task.
    """
    rows = _fetchall("SELECT metric_code FROM metrics ORDER BY metric_code;", (), db_path)
    return [r[0] for r in rows]


def get_metric_metadata(metric_code: str, db_path: str = _DB_FILE) -> Tuple[str, str]:
    """Given a `metric_code`, return a tuple (description, unit).

    Raises
    ------
    ValueError
        If the metric_code does not exist in the catalogue.
    """
    rows = _fetchall(
        "SELECT description, unit FROM metrics WHERE metric_code = ?;",
        (metric_code,),
        db_path,
    )
    if not rows:
        raise ValueError(f"Unknown metric_code '{metric_code}'.")
    return rows[0]  # (description, unit)


def search_metrics_by_keyword(keyword: str, db_path: str = _DB_FILE) -> List[str]:
    """Search `metrics` for rows whose *description* contains the given keyword
    (case-insensitive).  Returns a list of matching metric_codes.

    Useful for discovering the internal code corresponding to an English
    concept such as "remarketing".
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT metric_code FROM metrics WHERE lower(description) LIKE ? ORDER BY metric_code;",
        (pattern,),
        db_path,
    )
    return [r[0] for r in rows]


def get_metric_value(metric_code: str, year: int, db_path: str = _DB_FILE) -> float:
    """Retrieve the numeric *value* for a given metric_code + year combination.

    Parameters
    ----------
    metric_code : str
        Internal identifier, e.g. "REMARKETING_SUPPORT".
    year : int
        Four-digit calendar year.

    Returns
    -------
    float
        Raw numeric value stored in the database.  Consumers must interpret it
        according to the `unit` meta-data (obtainable via `get_metric_metadata`).
    """
    rows = _fetchall(
        "SELECT value FROM yearly_metric_values WHERE metric_code = ? AND year = ?;",
        (metric_code, year),
        db_path,
    )
    if not rows:
        raise ValueError(f"No data for metric '{metric_code}' in year {year}.")
    return float(rows[0][0])


def compute_absolute_difference(value_a: float, value_b: float) -> float:
    """Return |value_a − value_b| as a float (simple convenience helper)."""
    return abs(value_a - value_b)
