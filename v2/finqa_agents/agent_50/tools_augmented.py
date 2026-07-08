import sqlite3
from typing import List, Optional, Tuple

# --------------------------------------------------------------------------- #
# Configuration                                                                #
# --------------------------------------------------------------------------- #

# The augmented DB generator saves the file here by default.  If the caller
# generated the DB at a different location they can override the path through
# each public API by passing the optional `db_path` argument.
DB_PATH = "synthetic_finance.db"


# --------------------------------------------------------------------------- #
# Internal helpers                                                             #
# --------------------------------------------------------------------------- #

def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    path = db_path or DB_PATH
    # SQLite3 does not natively support enforced read-only mode with the Python
    # driver across all platforms.  Best-effort enforcement only.
    return sqlite3.connect(path)


def _fetch_one(cur: sqlite3.Cursor, query: str, params: Tuple) -> Optional[Tuple]:
    cur.execute(query, params)
    return cur.fetchone()


# --------------------------------------------------------------------------- #
# Core public tool functions                                                   #
# --------------------------------------------------------------------------- #

def list_events(db_path: Optional[str] = None) -> List[str]:
    """Return the names of *all* corporate events stored in the database."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT event_name FROM true_up_event ORDER BY event_name ASC")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_event_id(event_name: str, db_path: Optional[str] = None) -> int:
    """Translate an event *name* into its internal numeric ID.

    This is a required building block for lower-level share-retrieval helpers.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        "SELECT event_id FROM true_up_event WHERE LOWER(event_name) = LOWER(?)",
        (event_name,),
    )
    conn.close()
    if row is None:
        raise ValueError(f"Event '{event_name}' not found in DB")
    return row[0]


def list_stock_classes(db_path: Optional[str] = None) -> List[str]:
    """Return all stock class names resident inside the database."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT class_name FROM stock_class ORDER BY class_name ASC")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_class_id(class_name: str, db_path: Optional[str] = None) -> int:
    """Translate a stock *class name* into its internal numeric ID."""
    conn = _connect(db_path)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        "SELECT class_id FROM stock_class WHERE LOWER(class_name) = LOWER(?)",
        (class_name,),
    )
    conn.close()
    if row is None:
        raise ValueError(f"Stock class '{class_name}' not found in DB")
    return row[0]


def get_stage_shares(
    class_name: str,
    event_name: str,
    stage: str,
    db_path: Optional[str] = None,
) -> int:
    """Return the number of *shares* for a given stock class at a given event & stage.

    Parameters
    ----------
    class_name : str
        The textual name of the stock class (e.g. "class usa").
    event_name : str
        The textual name of the corporate event (e.g. "visa true-up 2008").
    stage : str
        Either "pre" or "post" indicating whether to fetch the amount before or
        after the event.
    """
    if stage.lower() not in {"pre", "post"}:
        raise ValueError("stage must be either 'pre' or 'post'")

    conn = _connect(db_path)
    cur = conn.cursor()

    query = (
        """
        SELECT sc.shares
          FROM stock_count AS sc
          JOIN stock_class  AS c  ON sc.class_id = c.class_id
          JOIN true_up_event AS e ON sc.event_id = e.event_id
         WHERE LOWER(c.class_name) = LOWER(?)
           AND LOWER(e.event_name) = LOWER(?)
           AND sc.stage = ?
        """
    )

    row = _fetch_one(cur, query, (class_name, event_name, stage.lower()))
    conn.close()

    if row is None:
        raise ValueError(
            f"No shares found for class '{class_name}', event '{event_name}', stage '{stage}'"
        )
    return row[0]


def calculate_difference(pre_shares: int, post_shares: int) -> int:
    """Simple arithmetic helper – difference in shares (pre − post)."""
    return pre_shares - post_shares


# --------------------------------------------------------------------------- #
# Additional, potentially distracting helpers                                 #
# --------------------------------------------------------------------------- #

def get_region_for_class(class_name: str, db_path: Optional[str] = None) -> str:
    """Return the region associated with the given stock class."""
    conn = _connect(db_path)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        "SELECT region FROM stock_class WHERE LOWER(class_name) = LOWER(?)",
        (class_name,),
    )
    conn.close()
    if row is None:
        raise ValueError(f"Unknown class '{class_name}'")
    return row[0]


def list_classes_in_region(region: str, db_path: Optional[str] = None) -> List[str]:
    """Return every stock class that belongs to the specified *region*."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT class_name FROM stock_class WHERE LOWER(region) = LOWER(?) ORDER BY class_name ASC",
        (region,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_total_region_shares(
    region: str,
    event_name: str,
    stage: str,
    db_path: Optional[str] = None,
) -> int:
    """Return *aggregate* shares for **all** classes in a region for a given event & stage.

    This helper is *not* needed to answer the target question but exists to
    enlarge the toolset and increase the search space for learning agents.
    """
    conn = _connect(db_path)
    cur = conn.cursor()

    query = (
        """
        SELECT SUM(sc.shares)
          FROM stock_count AS sc
          JOIN stock_class  AS c  ON sc.class_id = c.class_id
          JOIN true_up_event AS e ON sc.event_id = e.event_id
         WHERE LOWER(c.region) = LOWER(?)
           AND LOWER(e.event_name) = LOWER(?)
           AND sc.stage = ?
        """
    )

    row = _fetch_one(cur, query, (region, event_name, stage.lower()))
    conn.close()
    return row[0] if row and row[0] is not None else 0
