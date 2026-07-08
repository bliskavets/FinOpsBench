import os
import sqlite3
from typing import List, Optional

# Default path to the finance database.  This can be overridden by setting the
# environment variable  FINANCE_DB_PATH  before running the agent.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *new* sqlite3 connection to the synthetic finance DB."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"The finance database was not found at '{DB_PATH}'. Make sure the "
            "database is generated before using the tools."
        )
    # We open the DB in read-only mode to guard against accidental writes.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#                           FINANCIAL DATA TOOLS
# ---------------------------------------------------------------------------

def list_intangible_asset_categories() -> List[str]:
    """Return the names of all intangible-asset categories stored in the
    database.  This can be helpful when you are not sure about the exact
    spelling of a category.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT asset_category FROM intangible_useful_lives ORDER BY asset_category;"
        )
        return [row[0] for row in cur.fetchall()]


def get_useful_life_for_category(category: str) -> Optional[int]:
    """Given an intangible-asset *category* (case-insensitive), return its
    weighted-average useful life (in years).  If the category is not found
    the function returns **None**.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT useful_life_years
            FROM   intangible_useful_lives
            WHERE  LOWER(asset_category) = LOWER(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
