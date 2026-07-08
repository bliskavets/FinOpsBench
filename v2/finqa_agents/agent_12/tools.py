import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

###########################################################################
# Helper utilities (internal)                                             #
###########################################################################

def _connect():
    """Small helper that returns a sqlite3 connection to the synthetic DB.
    The connection is opened in *read-only* mode to prevent accidental
    writes from the agent.
    """
    # SQLite URI tricks: prepend `file:` and append `?mode=ro` for RO-mode
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###########################################################################
# Public tools exposed to the agent                                        #
###########################################################################

def get_reorg_item_amount(item_name: str, fiscal_year: int) -> float:
    """Return the dollar amount (in millions) of a specific re-organisation
    item for the requested fiscal year.

    Parameters
    ----------
    item_name : str
        Name of the line item exactly as it appears in the company’s
        disclosure (case insensitive match is performed under the hood).
    fiscal_year : int
        Four-digit year (e.g. 2013).

    Returns
    -------
    float
        Amount in *millions of USD*.
    """
    query = """
        SELECT amount_millions
        FROM reorg_items
        WHERE LOWER(item_name) = LOWER(?) AND fiscal_year = ?
    """
    with _connect() as conn:
        cur = conn.execute(query, (item_name, fiscal_year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for item '{item_name}' in {fiscal_year}.")
        return row[0]

def get_total_reorg_amount(fiscal_year: int) -> float:
    """Return the *total* amount (in millions) of all re-organisation items
    (net) recognised in a given fiscal year.

    This corresponds to the subtotal labelled something akin to ‘total
    reorganisation items, net’ in the financial statement.
    """
    query = "SELECT total_amount_millions FROM reorg_totals WHERE fiscal_year = ?"
    with _connect() as conn:
        cur = conn.execute(query, (fiscal_year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total found for fiscal year {fiscal_year}.")
        return row[0]

def list_reorg_items(fiscal_year: int) -> List[Tuple[str, float]]:
    """Return a list of all re-organisation line items (name and amount) for
    the specified year. This can help an agent perform exploratory data
    analysis before narrowing down to a specific line item.

    Returns a list of (item_name, amount_in_millions) tuples. Ordering is
    alphabetical to keep things deterministic.
    """
    query = """
        SELECT item_name, amount_millions
        FROM reorg_items
        WHERE fiscal_year = ?
        ORDER BY LOWER(item_name)
    """
    with _connect() as conn:
        cur = conn.execute(query, (fiscal_year,))
        return cur.fetchall()
