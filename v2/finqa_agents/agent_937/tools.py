import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location used by the generator


def _open_conn(db_path: str = DB_PATH):
    """Utility helper that opens a read-only connection to the SQLite DB."""
    # SQLite URI for read-only access. If the caller passes a plain path we
    # still build the URI form to guarantee the DB is never modified by tools.
    uri_path = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# ---------------------------------------------------------------------------
# Public tools that the agent can invoke
# ---------------------------------------------------------------------------

def get_total_investing_activity_change(year: int) -> float:
    """
    Return the total year-over-year increase in *net cash used in investing
    activities* for the specified year (in millions of US dollars).

    Example: ``get_total_investing_activity_change(2003)`` ➜ 88.1
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_increase_million
            FROM investing_activity_changes
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in investing_activity_changes table.")
        return row[0]


def get_investing_activity_change_by_cause(year: int, cause_keyword: str) -> float:
    """
    Return the magnitude (in millions of US dollars) that is attributed to a
    single *cause* of the change in net cash used in investing activities for
    the given year. The ``cause_keyword`` is matched case-insensitively using
    the SQL ``LIKE`` operator, so the caller does not have to supply the exact
    text stored in the database.

    Example: ``get_investing_activity_change_by_cause(2003, "construction")`` ➜ 57.4
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM investing_change_causes
            WHERE year = ? AND LOWER(cause) LIKE '%' || LOWER(?) || '%'
            """,
            (year, cause_keyword),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cause containing '{cause_keyword}' found for year {year} in investing_change_causes table."
            )
        return row[0]


def list_all_investing_activity_causes(year: int) -> List[Tuple[str, float]]:
    """
    Return a list of ``(cause, amount_million)`` tuples describing every driver
    of the year-over-year change in investing activities for the specified year.

    Although not strictly needed to answer the current question, this function
    can be useful for agents that first want to inspect *all* available causes
    before narrowing down their analysis.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cause, amount_million
            FROM investing_change_causes
            WHERE year = ?
            """,
            (year,),
        )
        return cur.fetchall()