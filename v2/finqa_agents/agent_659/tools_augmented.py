import sqlite3
from functools import lru_cache
from typing import List, Dict, Tuple

"""
Augmented tools that sit on top of the *augmented* SQLite schema produced by
`synthetic_db_generator_augmented.py`.

The database schema is recap-ed briefly for reference (do **not** rely on this
in the agent prompt):

    entities(entity_id PK, name UNIQUE, ticker, category)
    reports(report_id PK, report_date UNIQUE)
    cumulative_returns(entity_id, report_id, value, PK(entity_id, report_id))
    entity_to_peer_group(entity_id, peer_group_id)

These helpers purposefully expose only higher-level abstractions so an agent has
no direct SQL visibility.  Several auxiliary tools are provided that are *not*
needed for the ground-truth path – they are included to enlarge the action
space and increase the chance of wrong turns.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_conn(db_path: str = DEFAULT_DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Low-level id helpers (kept private)
# ---------------------------------------------------------------------------

def _entity_id(name: str) -> int:
    cur = _get_conn().execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?)", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown entity '{name}'.")
    return row[0]


def _report_id(date_iso: str) -> int:
    cur = _get_conn().execute("SELECT report_id FROM reports WHERE report_date=?", (date_iso,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown report date '{date_iso}'.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools – Entity / Report discovery
# ---------------------------------------------------------------------------

def list_all_entities() -> List[str]:
    """Return every entity name stored in the DB (lower-case)."""
    rows = _get_conn().execute("SELECT name FROM entities ORDER BY name").fetchall()
    return [r[0] for r in rows]


def list_report_dates() -> List[str]:
    """Return all report dates in ascending order (YYYY-MM-DD)."""
    rows = _get_conn().execute("SELECT report_date FROM reports ORDER BY report_date").fetchall()
    return [r[0] for r in rows]


def get_peer_group_name_for(entity_name: str) -> str:
    """Return the peer-group entity name that is *linked* to ``entity_name``.

    If multiple peer groups exist, the first one (arbitrary) is returned.
    Raises if no mapping exists.
    """
    eid = _entity_id(entity_name)
    cur = _get_conn().execute(
        """
        SELECT e2.name AS peer_name
        FROM entity_to_peer_group pg
        JOIN entities e2 ON e2.entity_id = pg.peer_group_id
        WHERE pg.entity_id=?
        LIMIT 1
        """,
        (eid,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No peer group mapped for '{entity_name}'.")
    return row[0]


# ---------------------------------------------------------------------------
# Value retrieval
# ---------------------------------------------------------------------------

def get_cumulative_value_on_date(entity_name: str, report_date: str) -> float:
    """Return the cumulative-return dollar value for ``entity_name`` at ``report_date``."""
    eid = _entity_id(entity_name)
    rid = _report_id(report_date)
    cur = _get_conn().execute(
        """
        SELECT value FROM cumulative_returns
        WHERE entity_id=? AND report_id=?
        """,
        (eid, rid),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No value for {entity_name} on {report_date}.")
    return row[0]


def get_entity_return_series(entity_name: str) -> Dict[str, float]:
    """Return {date_str: value} mapping for the full history of an entity."""
    eid = _entity_id(entity_name)
    rows = _get_conn().execute(
        """
        SELECT r.report_date, cr.value
        FROM cumulative_returns cr
        JOIN reports r ON r.report_id = cr.report_id
        WHERE cr.entity_id=?
        ORDER BY r.report_date
        """,
        (eid,),
    ).fetchall()
    return {r[0]: r[1] for r in rows}


# ---------------------------------------------------------------------------
# Math helper tools (pure Python – DB independent)
# ---------------------------------------------------------------------------

def calc_percent_change_for_period(start_value: float, end_value: float) -> int:
    """Return *rounded* integer percent change from start_value → end_value."""
    if start_value == 0:
        raise ValueError("Start value cannot be zero.")
    return round((end_value - start_value) / start_value * 100)


def difference_between_returns(return_a: float, return_b: float) -> int:
    """Difference ``return_a − return_b`` retained as integer."""
    return int(return_a - return_b)


# ---------------------------------------------------------------------------
# Additional *distractor* tools (not needed for the canonical solution)
# ---------------------------------------------------------------------------

def get_entities_by_category(category: str) -> List[str]:
    """Return all entity names that fall under a given *category* label."""
    rows = _get_conn().execute(
        "SELECT name FROM entities WHERE category IS NOT NULL AND category=? ORDER BY name",
        (category.lower(),),
    ).fetchall()
    return [r[0] for r in rows]


def average_return_for_category(category: str, start_date: str, end_date: str) -> float:
    """Compute the *average* percentage return for every entity in ``category``.

    Useful for benchmarking but irrelevant for the direct question. Rounds to 1
    decimal place.
    """
    names = get_entities_by_category(category)
    if not names:
        raise ValueError(f"No entities in category '{category}'.")

    start_id = _report_id(start_date)
    end_id = _report_id(end_date)

    returns: List[float] = []
    for name in names:
        eid = _entity_id(name)
        cur = _get_conn()
        start_val = cur.execute(
            "SELECT value FROM cumulative_returns WHERE entity_id=? AND report_id=?",
            (eid, start_id),
        ).fetchone()
        end_val = cur.execute(
            "SELECT value FROM cumulative_returns WHERE entity_id=? AND report_id=?",
            (eid, end_id),
        ).fetchone()
        if start_val and end_val and start_val[0] != 0:
            returns.append((end_val[0] - start_val[0]) / start_val[0] * 100)

    if not returns:
        raise ValueError("Insufficient data for average computation.")
    return round(sum(returns) / len(returns), 1)
