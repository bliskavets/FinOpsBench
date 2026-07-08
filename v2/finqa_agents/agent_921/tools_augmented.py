"""tools_augmented.py

Extended toolset for the augmented synthetic‐finance database produced by
`synthetic_db_generator_augmented.py`.

The database schema is intentionally more complex than in the minimal version
and introduces indirection via reference tables as well as multiple lease
categories (only *capital_lease* is relevant to the question).  These helper
functions act as high-level *tools* that an agent can call.  They intentionally
vary in abstraction level so that multi-hop reasoning is required to reach the
correct answer while leaving plenty of room for distractions.
"""

from pathlib import Path
from typing import Dict, List, Tuple, Union
import sqlite3

# ---------------------------------------------------------------------------
# Configuration / helpers
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _open_ro(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open the database in read-only mode (URI syntax)."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found.  Make sure to run the "
            "augmented DB generator first."
        )
    # The `mode=ro` parameter guarantees read-only access.
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core tools – these are sufficient (in combination) to answer the task
# ---------------------------------------------------------------------------

def get_category_id(category_name: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the internal ID for a lease category (e.g., "capital_lease")."""
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            "SELECT id FROM lease_categories WHERE name = ?", (category_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease category '{category_name}'.")
        return row[0]


def get_year_id(year_label: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the internal ID for a year label (e.g., "2016" or "thereafter")."""
    with _open_ro(db_path) as conn:
        cur = conn.execute("SELECT id FROM years WHERE label = ?", (year_label,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year label '{year_label}' not found in reference table.")
        return row[0]



def get_payment_amount(category_id: int, year_id: int, *, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the lease payment amount (in thousands of USD) for the given IDs."""
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount_thous
              FROM lease_payment_schedule
             WHERE category_id = ? AND year_id = ?
            """,
            (category_id, year_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No payment found for the supplied category_id / year_id combo.")
        return row[0]


def get_total_metric(category_id: int, metric_name: str, *, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return a summary metric (e.g., total_minimum_lease_payments) for a category."""
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount_thous
              FROM lease_totals
             WHERE category_id = ? AND metric = ?
            """,
            (category_id, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' not found for category_id {category_id}."
            )
        return row[0]


# ---------------------------------------------------------------------------
# Supplementary / diagnostic tools – useful for exploration but *not* required
# to obtain the answer.  They intentionally add noise and possible dead-ends.
# ---------------------------------------------------------------------------

def list_lease_categories(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[str]:
    """Return the names of all lease categories present in the DB."""
    with _open_ro(db_path) as conn:
        cur = conn.execute("SELECT name FROM lease_categories ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_year_labels(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[str]:
    """Return every year label in the reference table."""
    with _open_ro(db_path) as conn:
        cur = conn.execute("SELECT label FROM years ORDER BY label")
        return [row[0] for row in cur.fetchall()]


def get_all_metrics_for_category(category_name: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[Tuple[str, int]]:
    """Return *all* summary metrics (metric, amount) for the given category."""
    cat_id = get_category_id(category_name, db_path)
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            "SELECT metric, amount_thous FROM lease_totals WHERE category_id = ?",
            (cat_id,),
        )
        return cur.fetchall()


def list_payments_for_category(category_name: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> Dict[str, int]:
    """Return a mapping {year_label: amount_thous} for the specified category."""
    cat_id = get_category_id(category_name, db_path)
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            """
            SELECT years.label, lease_payment_schedule.amount_thous
              FROM lease_payment_schedule
              JOIN years ON years.id = lease_payment_schedule.year_id
             WHERE category_id = ?
             ORDER BY years.label
            """,
            (cat_id,),
        )
        return {label: amt for label, amt in cur.fetchall()}


# Completely unrelated decoy tool ------------------------------------------------------

def get_debt_maturity(year_label: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the amount of long-term debt maturing in the given year (decoy)."""
    with _open_ro(db_path) as conn:
        cur = conn.execute(
            "SELECT amount_thous FROM debt_maturities WHERE year = ?", (year_label,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No debt maturity data for year '{year_label}'.")
        return row[0]


__all__ = [
    # Core tools
    "get_category_id",
    "get_year_id",
    "get_payment_amount",
    "get_total_metric",
    # Supplementary / noisy tools
    "list_lease_categories",
    "list_year_labels",
    "get_all_metrics_for_category",
    "list_payments_for_category",
    "get_debt_maturity",
]