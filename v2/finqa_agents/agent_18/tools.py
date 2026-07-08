import os
import sqlite3
from functools import lru_cache
from typing import Dict, List

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

_DB_PATH_ENV = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the SQLite database.

    The evaluation harness always ensures that the database is generated **before**
    the agent starts.  We first look for an environment variable so that users can
    override the location if they wish; otherwise we fall back to the canonical
    file name.
    """
    return os.getenv(_DB_PATH_ENV, _DEFAULT_DB_PATH)


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached SQLite connection so that repeated tool invocations are
    cheap.  The connection is read-only: we *disable* all write operations by
    overriding `Connection.execute` with a wrapper that rejects modifying
    statements.  This guards against accidental data corruption by an agent.
    """

    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Make the connection effectively read-only by preventing any statement that
    # is not a SELECT (or PRAGMA read-only inquiries).
    original_execute = conn.execute  # keep reference to the original method

    def _safe_execute(sql: str, *args, **kwargs):  # type: ignore[override]
        stripped = sql.strip().lower()
        if not stripped.startswith("select") and not stripped.startswith("pragma"):
            raise RuntimeError("Write operations are not allowed through the tools interface.")
        return original_execute(sql, *args, **kwargs)

    conn.execute = _safe_execute  # type: ignore[assignment]
    return conn

###############################################################################
# Public tools
###############################################################################

def list_all_regions() -> List[str]:
    """Return the list of geographic regions for which we have facility counts."""
    conn = _get_connection()
    rows = conn.execute("""
        SELECT DISTINCT region
          FROM facility_counts
         ORDER BY region;
    """).fetchall()
    return [row["region"] for row in rows]


def get_facility_count(region: str, ownership: str) -> int:
    """Return the number of facilities for *region* that are *ownership*-typed.

    Parameters
    ----------
    region: str
        One of the regions returned by `list_all_regions()` (case insensitive).
    ownership: str
        Either "Owned" or "Leased" (case insensitive).
    """
    ownership_norm = ownership.capitalize()
    if ownership_norm not in {"Owned", "Leased"}:
        raise ValueError("ownership must be either 'Owned' or 'Leased'.")

    conn = _get_connection()
    row = conn.execute(
        """
        SELECT count
          FROM facility_counts
         WHERE lower(region) = lower(?)
           AND ownership = ?;
    """,
        (region, ownership_norm),
    ).fetchone()

    # If a (region, ownership) pair is missing we treat it as zero rather than
    # raising an exception.  This makes downstream arithmetic simpler.
    return int(row["count"]) if row is not None else 0


def compute_percentage(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Return a string with *numerator* as a percentage of *denominator*.

    The percentage is rounded to *decimals* decimal places and suffixed with the
    percent sign, e.g. 3.61%.
    """
    if denominator == 0:
        raise ZeroDivisionError("denominator cannot be zero while computing percentage")
    value = round((numerator / denominator) * 100, decimals)
    return f"{value:.{decimals}f}%"