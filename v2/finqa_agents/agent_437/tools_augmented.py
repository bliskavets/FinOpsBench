import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

###############################################################################
# Internal helper – obtain **read-only** connection to the augmented database #
###############################################################################

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented database.

    When *db_path* is omitted the function tries ``./synthetic_finance.db``.
    The URI flag ``mode=ro`` guarantees the tools never mutate data.
    """
    if db_path is None:
        db_path = "synthetic_finance.db"

    uri = f"file:{Path(db_path).as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Tool 1 – discover canonical categories by free-text search               #
###############################################################################

def search_canonical_categories(keyword: str, db_path: Optional[str] = None) -> List[str]:
    """Return *canonical* category names whose canonical_name contains *keyword*.

    The search is case-insensitive and matches substring occurrences:

        >>> search_canonical_categories("resell")
        ["securities purchased under agreements to resell"]
    """
    kw = f"%{keyword.lower()}%"
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT canonical_name
            FROM collateralized_categories
            WHERE LOWER(canonical_name) LIKE ? AND is_active = 1
            ORDER BY canonical_name;
            """,
            (kw,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

###############################################################################
# Tool 2 – list all aliases for a canonical category                        #
###############################################################################

def list_aliases_for_category(canonical_name: str, db_path: Optional[str] = None) -> List[str]:
    """Return every textual *alias* that maps to *canonical_name*.

    Raises ValueError if the canonical category is unknown.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT category_id FROM collateralized_categories WHERE canonical_name = ?;",
            (canonical_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown canonical category: {canonical_name}")
        cid = row[0]
        cur.execute(
            """
            SELECT alias_text
            FROM collateralized_aliases
            WHERE category_id = ?
            ORDER BY alias_text;
            """,
            (cid,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

###############################################################################
# Tool 3 – resolve arbitrary text (alias or canonical) → canonical          #
###############################################################################

def resolve_to_canonical(text: str, db_path: Optional[str] = None) -> str:
    """Return the *canonical_name* that corresponds to *text*.

    *text* may be either an alias or already the canonical name.  The lookup is
    case-insensitive and whitespace-insensitive.  Raises ``ValueError`` when
    resolution fails.
    """
    norm = text.lower().strip()

    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        # 1) direct canonical_name hit
        cur.execute(
            """
            SELECT canonical_name FROM collateralized_categories
            WHERE LOWER(canonical_name) = ?;
            """,
            (norm,),
        )
        rc = cur.fetchone()
        if rc is not None:
            return rc[0]

        # 2) alias hit
        cur.execute(
            """
            SELECT c.canonical_name
            FROM collateralized_aliases a
            JOIN collateralized_categories c USING (category_id)
            WHERE a.alias_text = ?;
            """,
            (norm,),
        )
        ra = cur.fetchone()
        if ra is not None:
            return ra[0]

        raise ValueError(f"Could not resolve text '{text}' to a canonical category.")
    finally:
        conn.close()

###############################################################################
# Tool 4 – obtain amount (in millions) for a canonical category & year      #
###############################################################################

def get_amount_for_year(canonical_name: str, year: int, db_path: Optional[str] = None) -> int:
    """Return *amount_mil* for *canonical_name* in fiscal *year*.

    Raises ``ValueError`` if the record is missing.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT category_id FROM collateralized_categories WHERE canonical_name = ?;",
            (canonical_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown canonical category '{canonical_name}'.")
        cid = row[0]
        cur.execute(
            """
            SELECT amount_mil
            FROM collateralized_amounts
            WHERE category_id = ? AND fiscal_year = ?;
            """,
            (cid, year),
        )
        amt = cur.fetchone()
        if amt is None:
            raise ValueError(f"No data for {canonical_name} in {year}.")
        return int(amt[0])
    finally:
        conn.close()

###############################################################################
# Tool 5 – arithmetic helper                                               #
###############################################################################

def calculate_difference(newer_value: int, older_value: int) -> int:
    """Return *newer_value − older_value* (can be negative)."""
    return newer_value - older_value

###############################################################################
# Exports                                                                   #
###############################################################################

__all__ = [
    "search_canonical_categories",
    "list_aliases_for_category",
    "resolve_to_canonical",
    "get_amount_for_year",
    "calculate_difference",
]