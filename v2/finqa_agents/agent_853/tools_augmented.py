import os
import sqlite3
from typing import List, Tuple, Optional

"""
Augmented tool-set that operates on the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

Design principles
-----------------
1.  Retain a *layer of abstraction* – the agent never issues raw SQL; instead
    it calls small, purpose-built helpers.
2.  Encourage **multi-hop reasoning** by *not* exposing an all-in-one helper for
    the final answer.  The agent needs to:
       • discover which facility types exist,
       • identify which of them are considered *in-scope* for the metric,
       • retrieve the individual counts, and
       • aggregate & compute the share for liquids terminals.
3.  Provide a handful of *distractor* tools that look useful but aren’t
    required.  Choosing poorly can lead to an incorrect answer, forcing the
    agent to plan carefully.
"""

# ---------------------------------------------------------------------------
# Database plumbing
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite file.

    Using URI mode with `immutable=1` protects the DB from accidental writes
    during agent execution.
    """
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# CORE tools – *necessary* (when combined) to solve the task
# ---------------------------------------------------------------------------

def list_all_facility_types() -> List[str]:
    """Return every `type_name` that exists in the database (any scope)."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT type_name FROM facility_types ORDER BY type_name")
        return [row[0] for row in cur.fetchall()]


def is_type_in_scope(type_name: str) -> bool:
    """Tell whether *type_name* is flagged as `is_in_scope = 1`.

    The *scope* flag is used by the dataset creator to indicate which facility
    types should be counted when computing headline metrics.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT is_in_scope FROM facility_types
             WHERE LOWER(type_name) = LOWER(?)
            """,
            (type_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown facility type: {type_name}")
        return bool(row[0])


def get_facility_count_for_type(type_name: str) -> int:
    """Return the number of individual facilities that belong to *type_name*.

    Internally it consults the materialised view/table `facility_aggregates`.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT fa.facility_count
              FROM facility_aggregates AS fa
              JOIN facility_types AS ft USING(type_id)
             WHERE LOWER(ft.type_name) = LOWER(?)
            """,
            (type_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown facility type: {type_name}")
        return int(row[0])


# ---------------------------------------------------------------------------
# SUPPLEMENTAL / DISTRACTOR tools – *not* required for the correct plan
# ---------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return the names of all high-level facility *categories*."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT category_name FROM facility_categories ORDER BY category_name")
        return [row[0] for row in cur.fetchall()]


def get_facility_count_by_category(category_name: str, include_out_of_scope: bool = False) -> int:
    """Return the total number of facilities whose *category* matches.

    By default (`include_out_of_scope = False`) ONLY facility types that are
    *in-scope* are counted.  Setting the flag to *True* counts everything in
    the category, regardless of scope.  This can be a **trap** if the agent
    picks categories that don’t align with the intended metric.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT SUM(fa.facility_count)
              FROM facility_aggregates AS fa
              JOIN facility_types  AS ft USING(type_id)
              JOIN facility_categories AS fc ON fc.category_id = ft.category_id
             WHERE LOWER(fc.category_name) = LOWER(?)
               AND (? = 1 OR ft.is_in_scope = 1)
            """,
            (category_name, int(include_out_of_scope)),
        )
        (total,) = cur.fetchone()
        return int(total or 0)


def get_average_capacity_for_type(type_name: str) -> Optional[float]:
    """Return the mean `capacity_mmbbl` for the requested *type_name*.

    Rows where capacity is NULL are ignored.  If *all* rows are NULL the
    function returns ``None``.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT AVG(capacity_mmbbl)
              FROM facilities AS f
              JOIN facility_types AS ft USING(type_id)
             WHERE LOWER(ft.type_name) = LOWER(?)
               AND capacity_mmbbl IS NOT NULL
            """,
            (type_name,),
        )
        (avg_val,) = cur.fetchone()
        return float(avg_val) if avg_val is not None else None


# ---------------------------------------------------------------------------
# Convenience – a quick way to inspect a *single* facility (not needed)
# ---------------------------------------------------------------------------

def get_random_facility_code(type_name: str) -> str:
    """Return a random facility_code belonging to *type_name* (FOR DEBUG)."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT facility_code
              FROM facilities AS f
              JOIN facility_types AS ft USING(type_id)
             WHERE LOWER(ft.type_name) = LOWER(?)
             ORDER BY RANDOM()
             LIMIT 1
            """,
            (type_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No facilities found for type: {type_name}")
        return row[0]
