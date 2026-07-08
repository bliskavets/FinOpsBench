import sqlite3
from pathlib import Path
from typing import List, Optional

"""
A toolbox specifically crafted for the **augmented** synthetic finance database that is
built by `synthetic_db_generator_augmented.py`.

The schema (recap)
------------------
segments(id, name)
asset_types(id, name)
useful_life_metrics(
    id,
    segment_id,      -- FK → segments.id
    asset_type_id,   -- FK → asset_types.id
    metric_name,     -- e.g. "weighted_average", "median", ...
    metric_value     -- integer number of years
)

None of the functions below exposes raw SQL to the agent.  Each tool provides a
focused, business-meaningful capability that can be combined with others to
solve complex questions.
"""

###############################################################################
# Internal helper – read-only connection                                      #
###############################################################################

def _get_ro_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented DB."""
    if db_path is None:
        db_path = "synthetic_finance.db"
    db_file = Path(db_path).resolve()
    if not db_file.exists():
        raise FileNotFoundError(
            f"Database '{db_file}' not found.  Did you run the augmented generator?"
        )
    # immutable=1 enforces read-only access (Python ≥3.8)
    return sqlite3.connect(f"file:{db_file.as_posix()}?mode=ro&immutable=1", uri=True)

###############################################################################
# TOOL 1 : Fetch segment ID                                                   #
###############################################################################

def fetch_segment_id(segment_name: str, *, db_path: Optional[str] = None) -> int:
    """Return the numeric ID of the business segment with the given *name*."""
    with _get_ro_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT id FROM segments WHERE LOWER(name)=LOWER(?)", (segment_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown segment name: {segment_name!r}")
        return row[0]

###############################################################################
# TOOL 2 : Fetch asset-type ID                                                #
###############################################################################

def fetch_asset_type_id(asset_type_name: str, *, db_path: Optional[str] = None) -> int:
    """Return the numeric ID for the specified *asset_type* (e.g. "software")."""
    with _get_ro_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT id FROM asset_types WHERE LOWER(name)=LOWER(?)", (asset_type_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown asset type: {asset_type_name!r}")
        return row[0]

###############################################################################
# TOOL 3 : Retrieve a useful-life metric                                      #
###############################################################################

def fetch_useful_life_metric(
    segment_id: int,
    asset_type_id: int,
    metric_name: str = "weighted_average",
    *,
    db_path: Optional[str] = None,
) -> int:
    """Return the *metric_value* for the given IDs and *metric_name*.

    The default metric is "weighted_average", which is the one usually needed
    for impairment and useful-life analyses.
    """
    with _get_ro_connection(db_path) as conn:
        cur = conn.execute(
            """
            SELECT metric_value
            FROM useful_life_metrics
            WHERE segment_id=? AND asset_type_id=? AND LOWER(metric_name)=LOWER(?)
            """,
            (segment_id, asset_type_id, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' not found for segment_id={segment_id} & asset_type_id={asset_type_id}"
            )
        return row[0]

###############################################################################
# TOOL 4 : List helper – available metric names                               #
###############################################################################

def list_available_metric_names(*, db_path: Optional[str] = None) -> List[str]:
    """Return a sorted list of *distinct* metric names present in the DB."""
    with _get_ro_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT DISTINCT metric_name FROM useful_life_metrics ORDER BY metric_name"
        )
        return [row[0] for row in cur.fetchall()]

###############################################################################
# TOOL 5 : List helper – asset types for a segment                            #
###############################################################################

def list_asset_types_for_segment(segment_name: str, *, db_path: Optional[str] = None) -> List[str]:
    """Return all asset-type *names* that have entries for the supplied segment."""
    seg_id = fetch_segment_id(segment_name, db_path=db_path)
    with _get_ro_connection(db_path) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT at.name
            FROM useful_life_metrics ulm
            JOIN asset_types at ON at.id = ulm.asset_type_id
            WHERE ulm.segment_id = ?
            ORDER BY at.name
            """,
            (seg_id,),
        )
        return [row[0] for row in cur.fetchall()]

# The tool names above are deliberately *granular* so that solving the task
# requires at least **three hops**:
#     segment_name ▶ segment_id ▶ asset_type_id ▶ metric_value
