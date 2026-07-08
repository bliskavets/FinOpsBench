import sqlite3
from pathlib import Path
from typing import List, Tuple

# Location of the augmented synthetic database (created by
# synthetic_db_generator_augmented.py)
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# LOW-LEVEL HELPERS
# ---------------------------------------------------------------------------

def _connect():
    """Return a new SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# ENTITY LOOK-UP TOOLS  (these help navigate the relational schema)
# ---------------------------------------------------------------------------

def find_company_ids(partial_name: str) -> List[Tuple[int, str]]:
    """Find companies whose name contains the given *partial_name* (case-insensitive).
    Returns a list of tuples (company_id, company_name).
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, name
        FROM companies
        WHERE name LIKE '%' || ? || '%' COLLATE NOCASE
        ORDER BY name
        """,
        (partial_name,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_fiscal_year_id(company_id: int, year: int) -> int:
    """Return the *fiscal_years.id* for a given company and fiscal year.
    Raises ValueError if the combination does not exist.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM fiscal_years
        WHERE company_id = ? AND year = ?
        """,
        (company_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No fiscal year record for company_id={company_id} and year={year}."
        )
    return row[0]


def list_line_items_by_category(category_name: str) -> List[str]:
    """Return the names of all line items that belong to *category_name*."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT li.name
        FROM line_items li
        JOIN categories c ON c.id = li.category_id
        WHERE c.name = ?
        ORDER BY li.name
        """,
        (category_name,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# FACT RETRIEVAL TOOLS  (return actual reported amounts)
# ---------------------------------------------------------------------------

def get_amount_thousands_usd(fiscal_year_id: int, line_item_name: str) -> int:
    """Return the *amount_thousands_usd* for the specified (fiscal_year_id, line_item).
    Raises ValueError if the fact is missing.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ra.amount_thousands_usd
        FROM reported_amounts ra
        JOIN line_items li ON li.id = ra.line_item_id
        WHERE ra.fiscal_year_id = ? AND li.name = ?
        """,
        (fiscal_year_id, line_item_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No reported amount for fiscal_year_id={fiscal_year_id} and line_item='{line_item_name}'."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# CONVENIENCE / HIGH-LEVEL WRAPPERS  (useful but not strictly necessary)
# ---------------------------------------------------------------------------

def get_company_amount(company_name: str, year: int, line_item_name: str) -> int:
    """Convenience wrapper that finds *company_name* (exact match, case-insensitive),
    then fetches the reported amount_thousands_usd for the given *year* and *line_item_name*.
    If multiple companies match, the first alphabetically is used.
    """
    matches = find_company_ids(company_name)
    if not matches:
        raise ValueError(f"Company '{company_name}' not found.")
    company_id = sorted(matches, key=lambda x: x[1])[0][0]
    fy_id = get_fiscal_year_id(company_id, year)
    return get_amount_thousands_usd(fy_id, line_item_name)


# ---------------------------------------------------------------------------
# DISTRACTOR TOOLS  (do not help answer the current question but exist to
#                    mislead a careless agent)
# ---------------------------------------------------------------------------

def list_liabilities_for_year(company_name: str, year: int) -> List[Tuple[str, int]]:
    """Return a list of (line_item_name, amount_thousands_usd) for all liability
    items for the given company and year. (Pure distraction for current task.)"""
    conn = _connect()
    cur = conn.cursor()

    # Resolve IDs
    matches = find_company_ids(company_name)
    if not matches:
        return []
    company_id = matches[0][0]
    try:
        fy_id = get_fiscal_year_id(company_id, year)
    except ValueError:
        return []

    cur.execute(
        """
        SELECT li.name, ra.amount_thousands_usd
        FROM reported_amounts ra
        JOIN line_items li ON li.id = ra.line_item_id
        JOIN categories c  ON c.id  = li.category_id
        WHERE ra.fiscal_year_id = ? AND c.name = 'Liabilities'
        """,
        (fy_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(r[0], int(r[1])) for r in rows]
