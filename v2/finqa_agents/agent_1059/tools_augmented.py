import sqlite3
from typing import List, Dict, Any, Tuple

"""
A richer toolset that sits on top of the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

The schema recap:
    property_types(id INTEGER PK, name TEXT, region TEXT)
    financials(id INTEGER PK,
               property_type_id INTEGER,  -- FK -> property_types.id
               year INTEGER,
               metric TEXT,               -- e.g. "pct_total_noi"
               value REAL)

The goal is **NOT** to expose raw SQL to the agent but to provide several
modular utilities that, when chained together, allow retrieval of complex
information—specifically the 2017 pct_total_noi for U.S. outpatient medical
(17.2%)—in two or more hops.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not intended to be used directly by the agent)            #
###############################################################################

def _conn():
    """Return a context-managed SQLite connection with FK enforcement on."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetchall(query: str, params: Tuple[Any, ...]) -> List[tuple]:
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple[Any, ...]):
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
# Tools exposed to the agent                                                  #
###############################################################################


def search_property_types(keyword: str) -> List[Dict[str, Any]]:
    """
    Return a list of property-type records whose *name* contains the supplied
    keyword (case-insensitive).  Each record is a dict with keys:
        id     – the internal numeric identifier (needed by other tools)
        name   – full property type name, e.g. "outpatient medical"
        region – region string, e.g. "US" or "CA"

    Example
    -------
    >>> search_property_types("outpatient")
    [
        {"id": 3, "name": "outpatient medical",     "region": "US"},
        {"id": 4, "name": "outpatient medical",     "region": "CA"},
        {"id": 5, "name": "outpatient ancillary",  "region": "US"}
    ]
    """
    rows = _fetchall(
        "SELECT id, name, region FROM property_types WHERE LOWER(name) LIKE LOWER(?) ORDER BY id;",
        (f"%{keyword}%",),
    )
    return [{"id": r[0], "name": r[1], "region": r[2]} for r in rows]


def list_available_years(property_type_id: int) -> List[int]:
    """
    Given a property_type_id, return all distinct fiscal years for which we have
    financial metrics.  Sorted ascending.
    """
    rows = _fetchall(
        "SELECT DISTINCT year FROM financials WHERE property_type_id=? ORDER BY year;",
        (property_type_id,),
    )
    return [r[0] for r in rows]


def list_available_metrics(property_type_id: int, year: int) -> List[str]:
    """
    Return every metric name recorded for the provided (property_type_id, year)
    pair.  This helps an agent discover what can be queried before actually
    fetching any single value.
    """
    rows = _fetchall(
        "SELECT DISTINCT metric FROM financials WHERE property_type_id=? AND year=? ORDER BY metric;",
        (property_type_id, year),
    )
    return [r[0] for r in rows]


def get_metric_value(property_type_id: int, year: int, metric: str) -> float:
    """
    Fetch the *numeric* value of a specific metric for the given
    (property_type_id, year) record.

    If the combination does not exist, ValueError is raised.
    """
    row = _fetchone(
        """
        SELECT value
          FROM financials
         WHERE property_type_id=? AND year=? AND metric=?
        """,
        (property_type_id, year, metric),
    )
    if row is None:
        raise ValueError("No record matches the provided (property_type_id, year, metric).")
    return float(row[0])

###############################################################################
# Distraction / decoy tools (non-essential)                                   #
###############################################################################


def get_random_financial_fact() -> str:
    """
    Return an arbitrary factual tidbit from the DB that *is not guaranteed* to
    be relevant to the main question.  Intended to increase the search space
    and potentially mislead less robust agents.
    """
    import random

    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM financials;")
        total = cur.fetchone()[0]
        idx = random.randint(0, total - 1)
        cur.execute("SELECT property_type_id, year, metric, value FROM financials LIMIT 1 OFFSET ?;", (idx,))
        p_id, yr, metric, val = cur.fetchone()
        # Resolve property_type name + region
        cur.execute("SELECT name, region FROM property_types WHERE id=?;", (p_id,))
        name, region = cur.fetchone()
        return f"In {yr}, metric '{metric}' for property type '{name}' ({region}) was {val}."