import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # location of the augmented sqlite DB

#######################################################################
#                         INTERNAL HELPERS                            #
#######################################################################

def _open_conn():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: tuple) -> Optional[sqlite3.Row]:
    conn = _open_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _open_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

#######################################################################
#                             TOOLS                                   #
#######################################################################

def list_categories() -> List[str]:
    """Return a list of all maturity/debt data categories available in the DB."""
    rows = _fetch_all("SELECT name FROM categories;", ())
    return [r["name"] for r in rows]


def list_labels_for_category(category_name: str) -> List[str]:
    """List every label that belongs to a specific category (helper / exploration)."""
    rows = _fetch_all(
        """
        SELECT m.label FROM maturities AS m
        JOIN categories AS c ON m.category_id = c.category_id
        WHERE c.name = ?;
        """,
        (category_name,),
    )
    return [r["label"] for r in rows]


def get_category_of_label(label: str) -> Optional[str]:
    """Return the category name that a particular label belongs to (None if not found)."""
    row = _fetch_one(
        """
        SELECT c.name AS cat_name FROM maturities AS m
        JOIN categories AS c ON m.category_id = c.category_id
        WHERE m.label = ?;
        """,
        (label,),
    )
    if row is None:
        return None
    return row["cat_name"]


def get_amount_for_label_in_category(label: str, category_name: str) -> int:
    """Retrieve the dollar amount for a label within a specified category.

    Args:
        label: e.g. "2011" or "total maturities".
        category_name: The exact category name (case-sensitive) the label lives under.

    Returns:
        The amount as an integer. Raises ValueError if not found.
    """
    row = _fetch_one(
        """
        SELECT m.amount FROM maturities AS m
        JOIN categories AS c ON m.category_id = c.category_id
        WHERE m.label = ? AND c.name = ?;
        """,
        (label, category_name),
    )
    if row is None:
        raise ValueError(f"Amount not found for label '{label}' in category '{category_name}'.")
    return row["amount"]


def sum_amounts_for_category(category_name: str) -> int:
    """Return the sum of all amounts that belong to a given category."""
    row = _fetch_one(
        """
        SELECT SUM(m.amount) as total FROM maturities AS m
        JOIN categories AS c ON m.category_id = c.category_id
        WHERE c.name = ?;
        """,
        (category_name,),
    )
    return row["total"] if row and row["total"] is not None else 0

# ------------------------- Generic helper ---------------------------

def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Compute percentage and format with trailing % sign rounded to `decimals`."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with zero denominator.")
    pct = round(100 * part / whole, decimals)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)

# --------------------------- Decoy tools ----------------------------

def sum_all_proforma_maturities() -> int:
    """Total of the pro-forma maturity category (decoy – not needed for the task)."""
    return sum_amounts_for_category("pro-forma maturity")


def get_nonrecourse_debt_total() -> int:
    """Aggregate of the non-recourse debt amounts (decoy)."""
    return sum_amounts_for_category("non-recourse debt")

#######################################################################
#                       EXPORT LIST                                   #
#######################################################################

__all__ = [
    "list_categories",
    "list_labels_for_category",
    "get_category_of_label",
    "get_amount_for_label_in_category",
    "sum_amounts_for_category",
    "compute_percentage",
    # decoys
    "sum_all_proforma_maturities",
    "get_nonrecourse_debt_total",
]