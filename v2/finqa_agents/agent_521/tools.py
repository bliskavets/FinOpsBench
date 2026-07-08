#!/usr/bin/env python
"""
tools.py

Abstractions that expose *only* the information necessary to solve the
question, hiding direct SQL access from the agent.  Every tool wraps a query
against the SQLite database produced by `synthetic_db_generator.py` and
returns a single, typed value.

Each tool description explains exactly what is returned so an agent can chain
calls together to reach the final answer (average shares per registered
holder).  Intentionally, no single tool returns that average – the agent must
combine the outputs of at least two tools and perform the arithmetic on its
own.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# Default path – the evaluation harness may copy / relocate the DB and pass a
# different path via the optional `db_path` parameter.
DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _open_conn(db_path: Optional[str | Path] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to *db_path*."""
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    # The `uri` flag lets us open the database in read-only mode so tools can
    # never mutate it.
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_outstanding_shares(snapshot_date: str, *, db_path: str | Path | None = None) -> int:  # noqa: D401
    """Return the number of *outstanding shares* for a given date.

    Parameters
    ----------
    snapshot_date
        ISO-8601 date string (YYYY-MM-DD) of the snapshot you are interested
        in (e.g. "2016-02-19").
    db_path
        Optional path to the SQLite database.  Omit to use the default path
        "synthetic_finance.db" in the current working directory.
    """
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            """
            SELECT outstanding_shares
            FROM   daily_shareholder_info
            WHERE  snapshot_date = ?
            """,
            (snapshot_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No outstanding share data found for snapshot_date='{snapshot_date}'."
            )
        return int(row[0])


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_registered_holder_count(snapshot_date: str, *, db_path: str | Path | None = None) -> int:  # noqa: D401
    """Return the *number of registered holders* for the specified date.

    Parameters
    ----------
    snapshot_date
        ISO-8601 date string (YYYY-MM-DD) (e.g. "2016-02-19").
    db_path
        Optional path to the SQLite database.  Defaults to "synthetic_finance.db".
    """
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            """
            SELECT registered_holders
            FROM   daily_shareholder_info
            WHERE  snapshot_date = ?
            """,
            (snapshot_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No registered holder data found for snapshot_date='{snapshot_date}'."
            )
        return int(row[0])
