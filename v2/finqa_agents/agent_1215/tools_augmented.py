#!/usr/bin/env python
"""
tools_augmented.py
------------------
A richer collection of *tools* that operate on the **augmented** synthetic
finance database produced by ``synthetic_db_generator_augmented.py``.

The guiding design principles are:

1.  Keep the question-relevant information *reachable* but *non-trivial* to
    extract.  The core path therefore requires **multiple hops**:

        a. Discover which stock classes are of "Class B" type via
           ``list_stock_classes_by_type``.
        b. For each such class fetch its share-count for the requested year via
           ``get_share_count``.

2.  Provide *additional* tools that look useful but are in fact irrelevant to
    the question, thereby increasing the environment’s complexity and
    encouraging better reasoning from the agent.

All functions are pure read-only helpers; they never mutate the database.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

###############################################################################
# Internal helpers ############################################################
###############################################################################

_DB_PATH: str = "synthetic_finance.db"  # default location used by the generator


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a cached SQLite connection in *read-only* mode (effectively).

    The connection lives for the duration of the process and is shared between
    tool calls so that we do not pay the connection-setup cost multiple times.
    """
    conn = sqlite3.connect(_DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn


###############################################################################
# Core question-relevant tools ################################################
###############################################################################

def list_stock_classes_by_type(class_type: str) -> List[str]:
    """Return all *stock-class names* (e.g. ``"class b-3 common stock"``) whose
    ``class_type`` matches the supplied argument.

    ``class_type`` must be one of ``"A"``, ``"B"`` or ``"PREFERRED"`` as
    defined by the database schema.
    """
    class_type = class_type.upper()
    valid_types = {"A", "B", "PREFERRED"}
    if class_type not in valid_types:
        raise ValueError(f"Invalid class_type '{class_type}'. Valid options: {sorted(valid_types)}")

    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT name
        FROM stock_class
        WHERE class_type = ?
        ORDER BY name;
        """,
        (class_type,),
    )
    return [row["name"] for row in cur.fetchall()]


def get_share_count(stock_class_name: str, year: int) -> float:
    """Return the *share-count* (in thousands) for a given stock class & year.

    Raises:
        ValueError: if no matching record exists in the database.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT si.shares_thousands
        FROM share_issuance si
        JOIN stock_class sc ON sc.id = si.stock_class_id
        WHERE sc.name = ? AND si.year = ?
        LIMIT 1;
        """,
        (stock_class_name, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No share-count found for stock_class='{stock_class_name}', year={year}."
        )
    return float(row["shares_thousands"])

###############################################################################
# Distraction / supplementary tools ##########################################
###############################################################################

def list_all_class_types() -> List[str]:
    """Return the distinct *class_type* identifiers present in the DB (e.g.
    ``["A", "B", "PREFERRED"]``).  Mostly a distraction but could be useful for
    schema exploration.
    """
    conn = _get_connection()
    cur = conn.execute("SELECT DISTINCT class_type FROM stock_class ORDER BY class_type;")
    return [row["class_type"] for row in cur.fetchall()]


def get_closing_price(stock_class_name: str, date_iso: str) -> Optional[float]:
    """Return the closing price (in USD) for *one* stock class on a specific
    ISO-formatted date (``yyyy-mm-dd``).  If no price is stored for that
    combination ``None`` is returned.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT sph.closing_price
        FROM share_price_history sph
        JOIN stock_class sc ON sc.id = sph.stock_class_id
        WHERE sc.name = ? AND sph.price_date = ?
        LIMIT 1;
        """,
        (stock_class_name, date_iso),
    )
    row = cur.fetchone()
    return None if row is None else float(row["closing_price"])


def list_corporate_actions(year: int) -> List[Tuple[str, str, str]]:
    """Return all corporate actions that occurred in the given ``year``.

    Records are returned as ``(action_date, stock_class_name, description)``
    tuples.  This is **not** needed for the target calculation but provides a
    tempting side-quest for the agent.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT ca.action_date, sc.name AS stock_class_name, ca.description
        FROM corporate_action ca
        JOIN stock_class sc ON sc.id = ca.stock_class_id
        WHERE substr(ca.action_date, 1, 4) = ?
        ORDER BY ca.action_date;
        """,
        (str(year),),
    )
    return [(row["action_date"], row["stock_class_name"], row["description"]) for row in cur.fetchall()]

###############################################################################
# Convenience aliases (shorter names) ########################################
###############################################################################
# For agents that prefer concise identifiers – purely cosmetic.

list_classes_by_type = list_stock_classes_by_type  # pylint: disable=invalid-name
shares_for          = get_share_count             # pylint: disable=invalid-name
