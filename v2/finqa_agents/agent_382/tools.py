import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

DB_PATH = Path("synthetic_finance.db")

#########################################################
# Helper – internal use only (NOT exposed as a tool)
#########################################################

def _open_conn():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # `uri=True` lets us open the file in read-only mode using the URI scheme
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

#########################################################
# TOOLS (exposed to the language-model agent)
#########################################################

def list_asset_categories_with_amounts(acquisition_name: str) -> List[Tuple[str, float]]:
    """Return a list of (asset_category_name, amount_thousands) allocated to the given acquisition.

    Parameters
    ----------
    acquisition_name : str
        Exact name of the acquisition (case-insensitive match).

    Returns
    -------
    List[Tuple[str, float]]
        Each tuple contains the category name and the amount (in thousands of
        dollars) allocated to that category for the specified acquisition.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ac.name, aaa.amount_thousands
            FROM acquisitions a
            JOIN acquisition_asset_allocations aaa ON aaa.acquisition_id = a.id
            JOIN asset_categories ac           ON ac.id = aaa.asset_category_id
            WHERE LOWER(a.name) = LOWER(?)
            ORDER BY ac.name;
            """,
            (acquisition_name,),
        )
        rows = cur.fetchall()
    return [(name, float(amount)) for name, amount in rows]


def is_asset_category_deductible(category_name: str) -> bool:
    """Return True if the given asset category is deductible for tax purposes.

    The function looks up the category in the database and returns the stored
    deductible flag.  If the category is not found, it returns False.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT deductible_for_tax
            FROM acquisition_asset_allocations aaa
            JOIN asset_categories ac ON ac.id = aaa.asset_category_id
            WHERE LOWER(ac.name) = LOWER(?)
            LIMIT 1;
            """,
            (category_name,),
        )
        row = cur.fetchone()
    return bool(row[0]) if row else False


def get_total_assets_amount(acquisition_name: str) -> float:
    """Return the total assets acquired (in thousands) for the given acquisition."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(aaa.amount_thousands)
            FROM acquisitions a
            JOIN acquisition_asset_allocations aaa ON aaa.acquisition_id = a.id
            WHERE LOWER(a.name) = LOWER(?);
            """,
            (acquisition_name,),
        )
        (total,) = cur.fetchone()
    return float(total or 0.0)