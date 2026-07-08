import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# tools_augmented.py – Abstractions that sit on top of the *augmented* schema
# produced by ``synthetic_db_generator_augmented.py``.  These helpers expose a
# human-friendly interface for an LLM agent while *hiding* the underlying SQL
# details such as table names, joins, NULL handling, etc.
# ---------------------------------------------------------------------------
# NOTE:  All call-sites assume the SQLite database lives at the path held in
#        environment variable ``SYNTHETIC_FINANCE_DB`` or, if that variable is
#        unset, ``./synthetic_finance.db`` in the current working directory.
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()):  # pragma: no cover
    """Run *query* with *params* against the SQLite DB and return ``list`` rows."""
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_obligation_categories() -> List[str]:
    """Return all contractual-obligation category *names* known to the system.

    Example return value::
        ["operating leases", "long-term debt", "total contractual obligations", ...]
    """
    rows = _query_db("SELECT name FROM obligation_categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_period_labels() -> List[str]:
    """Return all period labels that exist in the data model
    (e.g. ``[\"2008\", \"2009-2010\", \"total\", ...]``)."""
    rows = _query_db("SELECT label FROM periods ORDER BY id ASC;")
    return [r[0] for r in rows]


def get_amount_for_period(category: str, period_label: str) -> Optional[float]:
    """Return the *amount* (in millions) recorded for the given *category* and
    *period_label* combination.

    The lookup is case-insensitive on both arguments.  If the database entry is
    NULL / N.A. the function returns ``None`` so that downstream logic can
    decide whether to ignore or surface that absence.
    """
    rows = _query_db(
        """
        SELECT a.amount
          FROM category_period_amounts  AS a
          JOIN obligation_categories   AS c  ON c.id = a.category_id
          JOIN periods                 AS p  ON p.id = a.period_id
         WHERE lower(c.name)   = lower(?)
           AND lower(p.label)  = lower(?)
         LIMIT 1;
        """,
        (category, period_label),
    )
    if not rows:
        raise ValueError(
            f"Combination (category='{category}', period='{period_label}') not found in DB."
        )
    # The amount may be NULL in the DB – convert that to Python ``None``.
    return rows[0][0] if rows[0][0] is not None else None


def get_total_contractual_obligations(period_label: str = "total") -> float:
    """Return the *total contractual obligations* number for the requested period.

    This is a convenience wrapper so that the agent does **not** need to know
    that the grand total is stored as its own category row under the special
    category name ``total contractual obligations``.
    """
    amount = get_amount_for_period("total contractual obligations", period_label)
    if amount is None:
        raise RuntimeError(
            f"Total contractual obligations missing for period '{period_label}'."
        )
    return float(amount)


def calculate_percentage(numerator: float, denominator: float, *, round_to_int: bool = True) -> str:
    """Utility function that converts ``numerator`` / ``denominator`` into a
    percentage string (e.g. ``'23%'``).  The *round_to_int* flag controls whether
    the result should be rounded to the nearest integer prior to formatting.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100.0
    if round_to_int:
        pct = round(pct)
        return f"{pct}%"
    return f"{pct}"

# ---------------------------------------------------------------------------
# Decoy / distraction helpers (may lead the agent astray)
# ---------------------------------------------------------------------------


def get_average_amount_across_periods(category: str) -> Optional[float]:
    """Return the *average* amount across **all** periods for the specified
    *category*.  Period rows with NULL amounts are ignored in the averaging.

    This helper is *not* necessary for answering the benchmark question but is
    included as a red herring that less-robust agents might call, thinking the
    average has something to do with the desired metric.
    """
    rows = _query_db(
        """
        SELECT AVG(a.amount)
          FROM category_period_amounts AS a
          JOIN obligation_categories  AS c  ON c.id = a.category_id
         WHERE lower(c.name) = lower(?)
           AND a.amount IS NOT NULL;
        """,
        (category,),
    )
    avg_value = rows[0][0]
    return float(avg_value) if avg_value is not None else None