import sqlite3
from typing import List, Dict, Union

# Path to the augmented synthetic database.  The test harness may monkey-patch
# this value so keep it as a module level variable.
DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect():
    """Return a sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Union[sqlite3.Row, None]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row

# ---------------------------------------------------------------------------
# Publicly exposed TOOLS for the agent
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the full list of company names contained in the database."""
    rows = _fetchall("SELECT company_name FROM companies ORDER BY company_name;")
    return [r["company_name"] for r in rows]


def search_company(keyword: str) -> List[str]:
    """Return company names that *contain* the provided keyword (case-insensitive)."""
    like = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT company_name FROM companies
        WHERE lower(company_name) LIKE ?
        ORDER BY company_name;
        """,
        (like,),
    )
    return [r["company_name"] for r in rows]


def get_company_id(company_name: str) -> int:
    """Return the internal numeric id for the given company name."""
    row = _fetchone(
        "SELECT id FROM companies WHERE company_name = ? LIMIT 1;",
        (company_name,),
    )
    if row is None:
        raise ValueError(f"Company '{company_name}' not found.")
    return int(row["id"])


def list_asset_categories() -> List[str]:
    """Return all asset category names (e.g. current_asset, long_term_asset, liability)."""
    rows = _fetchall("SELECT category_name FROM asset_categories ORDER BY category_name;")
    return [r["category_name"] for r in rows]


def list_asset_names_for_company_category(company_id: int, category_name: str) -> List[str]:
    """Return asset names that belong to *company_id* and *category_name*."""
    rows = _fetchall(
        """
        SELECT a.asset_name
        FROM assets a
        JOIN asset_categories c ON c.id = a.category_id
        WHERE a.company_id = ? AND c.category_name = ?
        ORDER BY a.asset_name;
        """,
        (company_id, category_name),
    )
    return [r["asset_name"] for r in rows]


def get_asset_amount_millions(company_id: int, asset_name: str) -> Union[int, float]:
    """Return the numeric amount (in millions USD) for the given asset.

    The *asset_name* must match exactly (case-insensitive) for the provided
    *company_id*.
    """
    row = _fetchone(
        """
        SELECT amount_millions
        FROM assets
        WHERE company_id = ? AND lower(asset_name) = lower(?)
        LIMIT 1;
        """,
        (company_id, asset_name),
    )
    if row is None:
        raise ValueError(
            f"Asset '{asset_name}' for company_id={company_id} not found."
        )
    amount = row["amount_millions"]
    # Coerce to int when possible to keep comparison simple downstream
    return int(amount) if float(amount).is_integer() else float(amount)


def get_acquisition_details(acquiring_company: str, target_company: str) -> Dict[str, Union[str, int, float]]:
    """Return a dictionary with acquisition info (date & value) between two companies.

    This tool is *not* required to answer the current-assets question but adds
    extra information that could mislead simplistic strategies.
    """
    # Resolve ids first (raises if unknown)
    acq_id = get_company_id(acquiring_company)
    tgt_id = get_company_id(target_company)

    row = _fetchone(
        """
        SELECT acquisition_date, total_value_millions
        FROM acquisitions
        WHERE acquiring_company_id = ? AND target_company_id = ?
        LIMIT 1;
        """,
        (acq_id, tgt_id),
    )
    if row is None:
        raise ValueError("No acquisition found between the specified parties.")

    return {
        "acquisition_date": row["acquisition_date"],
        "total_value_millions": row["total_value_millions"],
    }


__all__ = [
    "list_companies",
    "search_company",
    "get_company_id",
    "list_asset_categories",
    "list_asset_names_for_company_category",
    "get_asset_amount_millions",
    "get_acquisition_details",
]