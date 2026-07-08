import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
#                            DATABASE CONNECTION
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *new* read-only connection to the augmented synthetic DB."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"The finance database was not found at '{DB_PATH}'. Make sure the "
            "augmented database is generated before using the tools."
        )
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
#                                TOOLS
# ---------------------------------------------------------------------------


def list_all_intangible_categories() -> List[str]:
    """Return the *primary names* of all intangible-asset categories stored in
    the database, sorted alphabetically.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT category_name FROM categories ORDER BY LOWER(category_name)"
        )
        return [row[0] for row in cur.fetchall()]


def get_category_id(name_or_alias: str) -> Optional[int]:
    """Resolve *name_or_alias* (case-insensitive) to a category_id.
    The function returns **None** when nothing matches.
    """
    norm = name_or_alias.strip().lower()
    with _get_connection() as conn:
        # First try a direct match on the primary name.
        cur = conn.execute(
            "SELECT category_id FROM categories WHERE LOWER(category_name) = ?",
            (norm,),
        )
        row = cur.fetchone()
        if row is not None:
            return int(row[0])
        # Fall back on the alias table.
        cur = conn.execute(
            "SELECT category_id FROM category_aliases WHERE LOWER(alias_name) = ?",
            (norm,),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])


def get_primary_name_for_category_id(category_id: int) -> Optional[str]:
    """Return the primary (canonical) *category_name* for *category_id*.
    Returns **None** when the id does not exist.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT category_name FROM categories WHERE category_id = ?",
            (category_id,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def list_stat_types_for_category(category_id: int) -> List[str]:
    """List all statistic types that are stored for the given category.
    Example result: ["weighted_average", "median", "mode"]
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT stat_type FROM useful_life_stats WHERE category_id = ? ORDER BY stat_type",
            (category_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_useful_life_stat(category_id: int, stat_type: str) -> Optional[int]:
    """Return the *years* value for (*category_id*, *stat_type*).
    Returns **None** if the pair is not present in the DB.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT years
            FROM   useful_life_stats
            WHERE  category_id = ? AND stat_type = ?
            """,
            (category_id, stat_type),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])

# ---------------------------------------------------------------------------
#                          DISTRACTOR / AUXILIARY TOOLS
# ---------------------------------------------------------------------------


def list_individual_assets_in_category(category_name: str) -> List[str]:
    """Return the *asset_name*s of all individual intangible assets that belong
    to *category_name*.  This information is **not** needed for the target
    question but is available to the agent as a potential distraction.
    """
    cat_id = get_category_id(category_name)
    if cat_id is None:
        return []
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT asset_name FROM intangible_assets WHERE category_id = ? ORDER BY asset_name",
            (cat_id,),
        )
        return [row[0] for row in cur.fetchall()]