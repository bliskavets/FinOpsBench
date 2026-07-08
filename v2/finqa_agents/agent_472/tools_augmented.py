import os
import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The location of the SQLite database is defined by an env‐var so that tests
# may point to a temporary DB.  A sane default is provided for convenience.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, parameters: tuple = ()) -> int:
    """Execute a SELECT that returns a single integer cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, parameters)
    value = cur.fetchone()[0]
    conn.close()
    return value


def _query_rows(sql: str, parameters: tuple = ()) -> List[tuple]:
    """Execute a SELECT that returns multiple rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, parameters)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – these are the only surface accessible to the agent
# ---------------------------------------------------------------------------

# 1) Discovery helpers
# --------------------

def list_active_segments() -> List[str]:
    """
    Returns a list with the names of all segments that are *currently included* in the
    companyʼs official reporting metrics (i.e. those flagged as active in the DB).
    """
    sql = "SELECT name FROM segments WHERE is_active = 1 ORDER BY name;"
    return [row[0] for row in _query_rows(sql)]


def list_inactive_segments() -> List[str]:
    """
    Returns the names of segments that are *excluded* from official KPIs.  These rows
    exist in the database purely for completeness and do *not* figure in the company
    wide percentage calculation.
    (This tool is intentionally provided as a potential distraction.)
    """
    sql = "SELECT name FROM segments WHERE is_active = 0 ORDER BY name;"
    return [row[0] for row in _query_rows(sql)]

# 2) Segment-level metrics
# ------------------------

def get_owned_facilities_count_for_segment(segment_name: str) -> int:
    """
    Given the *exact* segment name, returns how many facilities in that segment are
    *owned* by the company.
    """
    sql = """
        SELECT COUNT(*)
        FROM facilities AS f
        JOIN segments  AS s ON s.id = f.segment_id
        WHERE s.name = ?
          AND f.ownership_type = 'owned';
    """
    return _query_single_value(sql, (segment_name,))


def get_total_facilities_count_for_segment(segment_name: str) -> int:
    """
    Returns the *total* number of facilities (owned + leased) recorded for the
    specified segment.
    """
    sql = """
        SELECT COUNT(*)
        FROM facilities AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE s.name = ?;
    """
    return _query_single_value(sql, (segment_name,))

# 3) Company-wide aggregates (active segments only)
# -------------------------------------------------

def get_companywide_owned_facilities_active_only() -> int:
    """
    Returns the total *owned* facilities aggregated across *active* segments.
    """
    sql = """
        SELECT COUNT(*)
        FROM facilities AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE s.is_active = 1
          AND f.ownership_type = 'owned';
    """
    return _query_single_value(sql)


def get_companywide_total_facilities_active_only() -> int:
    """
    Returns the total number of facilities (owned + leased) across *active*
    segments.
    """
    sql = """
        SELECT COUNT(*)
        FROM facilities AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE s.is_active = 1;
    """
    return _query_single_value(sql)

# 4) Decoy company-wide aggregates (includes inactive) – may mislead an agent
# ---------------------------------------------------------------------------

def get_companywide_total_facilities_including_inactive() -> int:
    """
    Returns the grand total of facilities irrespective of whether a segment is
    active or inactive.  This number is *not* part of official KPI reporting and
    therefore not suitable for answering the target question, but is provided to
    make the tool set more challenging.
    """
    sql = "SELECT COUNT(*) FROM facilities;"
    return _query_single_value(sql)


def get_companywide_owned_facilities_including_inactive() -> int:
    """
    Same as the previous tool, but restricted to *owned* facilities.  Included as
    an additional distractor.
    """
    sql = "SELECT COUNT(*) FROM facilities WHERE ownership_type = 'owned';"
    return _query_single_value(sql)