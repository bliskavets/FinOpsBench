import os
import sqlite3
import random
from typing import List, Tuple, Union

"""
Augmented tool-kit to interact (indirectly) with the synthetic_finance.db file
built by `synthetic_db_generator_augmented.py`.

The *public* functions defined below are the only surfaces that will be exposed
to the agent.  None of them allows arbitrary SQL – they are purpose-built,
coarse-grained helpers that an agent must compose to obtain the information
needed to answer the question.
"""

__all__ = [
    # discovery helpers
    "list_market_names",
    "get_market_id",
    "list_available_metrics",
    "get_target_metric_name",
    # data-access helpers
    "get_supply_value",
    "calculate_percentage",
    "round_to_whole",
    # distracting / red-herring helpers
    "get_average_cabin_size_sqft",
    "get_total_passengers",
]

_DB_FILE = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _get_connection():
    """Open a *read-only* SQLite connection to the synthetic DB."""
    # NB: `mode=ro` prevents any accidental/hostile modifications.
    return sqlite3.connect(f"file:{_DB_FILE}?mode=ro", uri=True)


def _query_single(
    year: int, market_id: int, metric: str, *, raise_if_missing: bool = True
) -> Union[int, None]:
    """Return the `supply` for the (year, market_id, metric) triple.

    If no row exists and *raise_if_missing* is False, return None; otherwise
    raise KeyError – useful for the public wrappers that need to handle
    absence differently.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT supply
          FROM berth_supply
         WHERE year      = ?
           AND market_id = ?
           AND metric    = ?
        """,
        (year, market_id, metric),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        if raise_if_missing:
            raise KeyError(
                f"No data for year={year}, market_id={market_id}, metric='{metric}'"
            )
        return None
    return row[0]


# ---------------------------------------------------------------------------
# Discovery helpers – allow an agent to explore the schema without exposing
# SQL.  These add an extra hop to the reasoning chain compared with the minimal
# tool-set.
# ---------------------------------------------------------------------------

def list_market_names() -> List[str]:
    """Return the list of *all* market names known to the system (e.g. global,
    north_america, europe …).  Order is alphabetical for determinism.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT market_name FROM markets ORDER BY market_name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_market_id(market_name: str) -> int:
    """Return the internal numeric identifier for *market_name*."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT market_id FROM markets WHERE market_name = ?;", (market_name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise KeyError(f"Unknown market_name '{market_name}'")
    return row[0]


def list_available_metrics() -> List[str]:
    """Return the list of distinct *metric* labels present in the fact table.

    This is mostly for exploration – agents will learn that the only relevant
    metric for berth-supply questions is the one returned by
    `get_target_metric_name()`; the others act as red herrings.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metric FROM berth_supply ORDER BY metric ASC;")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_target_metric_name() -> str:
    """Return the canonical metric label conveying *weighted-average berth
    supply* figures.  Hard-coded so that an agent must obtain it explicitly
    instead of magically knowing the primary metric.
    """
    return "TARGET"


# ---------------------------------------------------------------------------
# Data-access helpers
# ---------------------------------------------------------------------------

def get_supply_value(year: int, market_id: int, metric: str) -> int:
    """Return the numeric *supply* value for the triple (year, market_id, metric).

    The function purposefully requires *market_id* (not the friendlier name)
    and the *metric* label so that an agent has to combine several discovery
    helpers before obtaining the right figure – thereby enforcing a multi-hop
    reasoning path.
    """
    return _query_single(year, market_id, metric)


# ---------------------------------------------------------------------------
# Pure-Python utility helpers (math-y stuff) – identical to the basic variant
# ---------------------------------------------------------------------------

def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> float:
    """Return *part* expressed as a percentage of *whole* (unrounded)."""
    if whole == 0:
        raise ZeroDivisionError("'whole' argument must not be zero")
    return (part / whole) * 100.0


def round_to_whole(number: Union[int, float]) -> int:
    """Round *number* to the nearest integer (banker’s rounding)."""
    return int(round(number))


# ---------------------------------------------------------------------------
# Distractor helpers – supply information that *looks* relevant but is not.
# ---------------------------------------------------------------------------

def _random_placeholder() -> int:
    """Return a deterministic pseudo-random integer – used for red herrings."""
    rng = random.Random(12345)
    return rng.randint(1_000, 9_999)


def get_average_cabin_size_sqft(year: int, market_name: str) -> int:
    """Return the *average cabin size* (in square feet) for the given cruise
    market and year.  The value is irrelevant for the current task – it exists
    purely to tempt simplistic agents into wrong turns.
    """
    # We recycle the berth_supply table even for this bogus metric so that the
    # data remain coherent with the DB.
    metric = "average_cabin_size_sqft"
    market_id = get_market_id(market_name)
    try:
        return _query_single(year, market_id, metric, raise_if_missing=False) or _random_placeholder()
    except Exception:
        return _random_placeholder()


def get_total_passengers(year: int, market_name: str) -> int:
    """Return the total number of passengers carried in *year*/*market*.  This
    is another deliberate red herring for the agent.
    """
    metric = "total_passengers"
    market_id = get_market_id(market_name)
    try:
        return _query_single(year, market_id, metric, raise_if_missing=False) or _random_placeholder()
    except Exception:
        return _random_placeholder()