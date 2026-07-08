import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"


def _connect():
    """Internal helper to obtain a read-only connection to the synthetic DB."""
    # SQLite supports URI filenames. The immutable=1 query param opens the DB read-only.
    return sqlite3.connect(f"file:{_DB_PATH}?immutable=1", uri=True)


# -----------------------------------------------------------------------------
# Public tools that an agent may call
# -----------------------------------------------------------------------------

def list_note_issuances(issuer: str, start_year: int, end_year: int) -> List[int]:
    """
    Return a list of amounts (in thousands of US$) for every note issuance by the
    given issuer where the issue year is between *start_year* and *end_year*
    (inclusive).

    Example use-case: An analyst needs all Kilimanjaro issuances from 2014 to
    2015, then aggregates them using another tool.
    """
    query = (
        "SELECT amount_thousand FROM issuances "
        "WHERE issuer = ? AND CAST(strftime('%Y', issue_date) AS INTEGER) BETWEEN ? AND ?"
    )

    with _connect() as conn:
        rows = conn.execute(query, (issuer, start_year, end_year)).fetchall()

    # rows is a list of 1-tuples; flatten to plain integers
    return [row[0] for row in rows]


def sum_amounts(amounts: List[int]) -> int:
    """
    Return the arithmetic sum of the integers in *amounts*.

    Designed as a separate tool so that arriving at the final answer requires
    multiple tool invocations rather than a single direct database call.
    """
    return sum(amounts)