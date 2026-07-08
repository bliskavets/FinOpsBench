import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# Default path to the SQLite database generated in step 2
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection(db_path: Path = DB_PATH):
    """Internal helper to open a read-only connection to the synthetic database."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' does not exist. Run synthetic_db_generator.py first."
        )
    # uri mode=ro prevents accidental writes through the tools
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1 – fetch the monetary amount for a specific purchase-consideration item
# ---------------------------------------------------------------------------

def get_amount_for_item(item_name: str) -> Optional[float]:
    """Return the dollar amount (in millions) associated with a given purchase-consideration item.

    Parameters
    ----------
    item_name : str
        The exact name of the line-item to look up. Case-insensitive.

    Returns
    -------
    Optional[float]
        The numeric value in millions of USD, or None if the item is not found.
    """
    query = """
        SELECT amount_millions
        FROM purchase_consideration_items
        WHERE LOWER(item_name) = LOWER(?)
    """
    with _get_connection() as con:
        cur = con.execute(query, (item_name,))
        row = cur.fetchone()
        return row[0] if row is not None else None


# ---------------------------------------------------------------------------
# Tool 2 – obtain the total purchase consideration value
# ---------------------------------------------------------------------------

def get_total_purchase_consideration() -> float:
    """Return the total purchase consideration amount (in millions of USD)."""
    value = get_amount_for_item("total purchase consideration")
    if value is None:
        raise ValueError("Total purchase consideration not found in database.")
    return value


# ---------------------------------------------------------------------------
# Tool 3 – list the available purchase-consideration items (distractor/helper)
# ---------------------------------------------------------------------------

def list_purchase_consideration_items() -> List[Tuple[str, float]]:
    """Return a list of (item_name, amount_millions) tuples for all line-items.

    This tool is mostly useful for exploration. It is not strictly required to
    solve the main task but may be helpful for an agent to inspect what data
    are available.
    """
    query = "SELECT item_name, amount_millions FROM purchase_consideration_items ORDER BY id;"
    with _get_connection() as con:
        return con.execute(query).fetchall()
