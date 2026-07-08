"""Tools available for the agent to reason about cumulative shareholder-return data.
All functions are written as small, independent abstractions on top of the
SQLite database created by `synthetic_db_generator.py`.

Every tool contains a concise docstring explaining its purpose so that a
language-model agent can decide when and how to call it.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# Default location of the synthetic database (can be overridden with the
# environment variable `SYNTHETIC_FINANCE_DB` if desired).
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###########################################################################
# Internal helpers (NOT exposed to the agent)                             #
###########################################################################

def _connect():
    """Return a read-only SQLite connection to the synthetic database."""
    # The URI flag `mode=ro` opens the DB in read-only mode which is safer for
    # shared evaluation environments.
    uri_path = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)

###########################################################################
# Public tools                                                            #
###########################################################################

def list_available_entities() -> List[str]:
    """Return a list of all entities for which cumulative-return data exists."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT DISTINCT entity FROM performance_returns ORDER BY entity;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_cumulative_value_on(entity: str, date_iso: str) -> float:
    """Return the cumulative value of $100 invested in `entity` on `date_iso`.

    Parameters
    ----------
    entity : str
        Exact name of the entity/benchmark (e.g. "united parcel service inc.").
    date_iso : str
        Date in ISO format YYYY-MM-DD (e.g. "2016-12-31").
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT cumulative_value
            FROM performance_returns
            WHERE entity = ? AND date = ?
            """,
            (entity.lower(), date_iso),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative value found for entity '{entity}' on date '{date_iso}'."
            )
        return float(row[0])


def get_initial_cumulative_value(entity: str) -> Tuple[str, float]:
    """Return the earliest date and cumulative value recorded for `entity`.

    Typically this is $100.00 on the first measurement date, but the tool
    purposely returns both (date, value) so that an agent does not need to
    assume either one.
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT date, cumulative_value
            FROM performance_returns
            WHERE entity = ?
            ORDER BY date ASC
            LIMIT 1
            """,
            (entity.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Entity '{entity}' not found in the database.")
        return row[0], float(row[1])


def calculate_absolute_return(initial_value: float, final_value: float) -> float:
    """Convert an initial and final dollar value into an absolute return (Δ$).

    The absolute return here is defined as `final_value - initial_value`.
    Because the initial value is $100, the numerical result can also be read
    as a percentage-point return.
    """
    return final_value - initial_value


def compute_difference(value_a: float, value_b: float) -> float:
    """Return `value_a - value_b` (useful for comparing two returns)."""
    return value_a - value_b
