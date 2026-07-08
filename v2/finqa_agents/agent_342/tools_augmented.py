import sqlite3
from typing import List

# Path to the augmented database produced by ``synthetic_db_generator_augmented.py``.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run SELECT and return all rows (utility wrapper)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()):  # noqa: D401 simple helper
    """Run SELECT that is expected to return a single row with a single column."""
    rows = _fetchall(query, params)
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# Exposed tools – only the higher-level abstractions, *never* raw SQL access.
# ---------------------------------------------------------------------------

def list_lease_categories() -> List[str]:
    """Return all available lease *category* names (e.g. "Operating", "Finance")."""
    rows = _fetchall("SELECT name FROM lease_categories ORDER BY name;")
    return [r[0] for r in rows]


def list_year_labels_for_category(category_name: str) -> List[str]:
    """Return the distinct year labels that have payments scheduled for a given category."""
    rows = _fetchall(
        """
        SELECT DISTINCT lp.year_label
        FROM lease_payments lp
        JOIN lease_categories lc ON lc.id = lp.category_id
        WHERE lc.name = ?
        ORDER BY lp.year_label
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_lease_payment_amount(category_name: str, year_label: str) -> int:
    """Return the lease payment *amount* (in thousands USD) for the specified category/year.

    Example
    -------
    >>> get_lease_payment_amount("Operating", "2008")
    5335
    """
    amount = _fetchone(
        """
        SELECT lp.amount_thousands
        FROM lease_payments lp
        JOIN lease_categories lc ON lc.id = lp.category_id
        WHERE lc.name = ? AND lp.year_label = ?
        """,
        (category_name, year_label),
    )
    return int(amount) if amount is not None else None


def get_total_lease_payments_for_category(category_name: str) -> int:
    """Return the *total* (sum of all years) lease payments for the given category."""
    total = _fetchone(
        """
        SELECT SUM(lp.amount_thousands)
        FROM lease_payments lp
        JOIN lease_categories lc ON lc.id = lp.category_id
        WHERE lc.name = ?
        """,
        (category_name,),
    )
    return int(total) if total is not None else None


# ----------------------------------------------------------------------------
# Distractor / supplementary tools (do *not* assist in computing the answer).
# ----------------------------------------------------------------------------

def list_locations() -> List[str]:
    """Return names of all lease locations (for realism / potential distraction)."""
    rows = _fetchall("SELECT location_name FROM lease_locations ORDER BY location_name;")
    return [r[0] for r in rows]


def get_locations_for_category(category_name: str) -> List[str]:
    """Return locations linked to any payment belonging to the specified category."""
    rows = _fetchall(
        """
        SELECT DISTINCT ll.location_name
        FROM lease_locations ll
        JOIN lease_payment_locations lpl ON lpl.location_id = ll.id
        JOIN lease_payments lp ON lp.id = lpl.payment_id
        JOIN lease_categories lc ON lc.id = lp.category_id
        WHERE lc.name = ?
        ORDER BY ll.location_name;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


__all__ = [
    "list_lease_categories",
    "list_year_labels_for_category",
    "get_lease_payment_amount",
    "get_total_lease_payments_for_category",
    # Distractor helpers
    "list_locations",
    "get_locations_for_category",
]