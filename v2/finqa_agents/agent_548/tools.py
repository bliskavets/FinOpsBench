"""tools.py

A collection of high-level helper functions ("tools") that give controlled
read-only access to the underlying synthetic_finance.db database created in
step 2.  Each tool wraps a very specific query so that an agent has to combine
several of them (multi-hop reasoning) in order to arrive at the final answer.

All amounts are stored in millions of US dollars exactly as they appear in the
original disclosure.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Dict, List, Optional, Tuple

_DB_PATH_ENV = "SYNTHETIC_DB_PATH"  # allows the caller to override the location
_DEFAULT_DB = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection to the synthetic database (read-only).

    The location of the file can be overridden for testing by setting the
    environment variable ``SYNTHETIC_DB_PATH``; otherwise we use the default
    filename in the current working directory.
    """

    db_path = os.getenv(_DB_PATH_ENV, _DEFAULT_DB)
    # sqlite3 by default opens in read-write mode; opening read-only makes it
    # clear we never mutate the DB from the tool layer.
    uri_path = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# ---------------------------------------------------------------------------
#  TOOL 1: list_available_lease_labels
# ---------------------------------------------------------------------------

def list_available_lease_labels() -> List[str]:
    """Return a list of all labels present in the *lease_payments* table.

    Example result (order not guaranteed):
        ["2009", "2010", "2011", "total_minimum_lease_payments", ...]

    An agent can use this to discover what keys are available before requesting
    specific numbers.
    """

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT label FROM lease_payments;")
        labels = [row[0] for row in cur.fetchall()]
    return labels


# ---------------------------------------------------------------------------
#  TOOL 2: get_yearly_lease_amounts
# ---------------------------------------------------------------------------

def get_yearly_lease_amounts(label: str) -> Dict[str, Optional[float]]:
    """Return the operating and capital lease amounts for the given *label*.

    Parameters
    ----------
    label : str
        A value previously returned by *list_available_lease_labels*.  Typical
        examples are a year such as "2009" or descriptive aggregates like
        "later years".

    Returns
    -------
    dict
        {"operating": <float or None>, "capital": <float or None>}
    """

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT operating, capital FROM lease_payments WHERE label = ?;",
            (label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease label: {label}")
        operating, capital = row
    return {"operating": operating, "capital": capital}


# ---------------------------------------------------------------------------
#  TOOL 3: get_total_minimum_lease_payments
# ---------------------------------------------------------------------------

def get_total_minimum_lease_payments(component: str = "both") -> float:
    """Return the aggregate total minimum lease payments.

    Parameters
    ----------
    component : {"operating", "capital", "both"}
        * "operating" – only the operating-lease portion.
        * "capital"   – only the capital-lease portion.
        * "both"      – sum of operating and capital amounts.

    Returns
    -------
    float
        The requested total in millions of US dollars.
    """

    row = get_yearly_lease_amounts("total_minimum_lease_payments")
    if component == "operating":
        return row["operating"]
    if component == "capital":
        return row["capital"]
    if component == "both":
        return row["operating"] + row["capital"]
    raise ValueError("component must be 'operating', 'capital', or 'both'")


# ---------------------------------------------------------------------------
# Helper (non-tool) utility that *agents are not expected to call directly*.
# ---------------------------------------------------------------------------

def _pretty_json(data) -> str:  # pragma: no cover
    """Pretty-print data for debugging (not registered as a tool)."""

    return json.dumps(data, indent=2, sort_keys=True)
