import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

# ----------------------------- Helper utilities -----------------------------

def _fetch_one(query: str, params: tuple = ()) -> float:
    """Internal helper that executes a SELECT query expected to return one row/one value."""
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        con.close()

# ----------------------------- Public tools ---------------------------------

def list_obligation_categories() -> List[str]:
    """
    Return the list of all obligation categories available in the database.
    Useful for discovery when the exact wording of a category is unknown.
    """
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute("SELECT category FROM obligations ORDER BY category;")
        return [row[0] for row in cur.fetchall()]
    finally:
        con.close()


def get_total_payments(category: str) -> float:
    """
    Given a specific obligation category, return the *total* amount of payments due
    across all periods (numeric value, in millions).
    """
    return _fetch_one(
        "SELECT total FROM obligations WHERE category = ?;",
        (category,),
    )


def get_payments_due_after_2024(category: str) -> float:
    """
    Given a specific obligation category, return the amount of payments that are
    scheduled for the period labelled 'thereafter' (i.e., occurring after fiscal
    year 2024).  Returned as a numeric value, in millions.
    """
    return _fetch_one(
        "SELECT thereafter FROM obligations WHERE category = ?;",
        (category,),
    )