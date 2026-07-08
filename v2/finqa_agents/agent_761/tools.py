import sqlite3
from typing import List

"""
A curated set of helper functions ("tools") that an agent can invoke to reason
about prepaid and other current assets in the synthetic finance database.
All monetary figures are stored and returned in thousands of U.S. dollars, 
exactly as they appear in the underlying filing.

The tools are intentionally low-level so that an agent must chain several of
them together (multi-hop reasoning) to arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"  # Default location of the SQLite file.

def _connect(db_path: str = DB_PATH):
    """Internal helper to get a read-only connection to the SQLite database."""
    return sqlite3.connect(db_path)

# -------------------------------------------------------------------------
# Tool 1.
# -------------------------------------------------------------------------

def list_tax_related_captions() -> List[str]:
    """Return the captions that represent tax-related current assets.

    The list is derived from domain knowledge (prepaid income taxes as well as
    indirect consumption taxes such as VAT/GST).  An agent can use this list
    in combination with the other tools to identify which line items should
    be aggregated when the task is about tax-related assets.
    """
    return [
        "prepaid income tax",
        "value added tax and other consumption tax receivables",
    ]

# -------------------------------------------------------------------------
# Tool 2.
# -------------------------------------------------------------------------

def get_prepaid_current_asset_amount(year: int, caption: str) -> int:
    """Retrieve the amount (in kUSD) for a specific caption in a given year.

    Example usage:
        amount = get_prepaid_current_asset_amount(2011, "prepaid income tax")
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_kusd
        FROM prepaid_other_current_assets
        WHERE year = ? AND caption = ?
        """,
        (year, caption),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No data found for year {year}, caption '{caption}'.")
    return row[0]

# -------------------------------------------------------------------------
# Tool 3.
# -------------------------------------------------------------------------

def get_total_prepaid_current_assets(year: int) -> int:
    """Return the consolidated total (the "balance" row) for the given year."""
    return get_prepaid_current_asset_amount(year, "balance")
