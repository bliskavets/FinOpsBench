import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Default location of the generated SQLite DB


def _get_connection():
    """Internal helper to obtain a SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tools that will be exposed to the agent
# ---------------------------------------------------------------------------

def list_unrecognized_tax_benefit_balances() -> List[Dict]:
    """
    Return a list with high-level information about every recorded balance of
    unrecognized tax benefits that exists in the database.

    Each element of the returned list is a dict with the following keys:
        id            – internal identifier that can be used to fetch the amount
        fiscal_year   – the fiscal year the balance relates to (integer)
        balance_date  – textual description of the balance date (string)

    The actual monetary amount is intentionally *not* returned by this function
    to force the caller to perform an additional hop (using
    `get_unrecognized_tax_benefit_balance_by_id`) in order to obtain the exact
    value.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, fiscal_year, balance_date
            FROM unrecognized_tax_benefits
            ORDER BY fiscal_year ASC, id ASC;
            """
        )
        rows = cur.fetchall()

    # Convert to list of dictionaries so that the agent gets a friendlier view
    result = [
        {"id": row[0], "fiscal_year": row[1], "balance_date": row[2]} for row in rows
    ]
    return result


def get_unrecognized_tax_benefit_balance_by_id(balance_id: int) -> int:
    """
    Given a balance *id* (obtained from `list_unrecognized_tax_benefit_balances`),
    return the corresponding monetary amount expressed in *thousands of
    dollars* (integer).

    Example:
        >>> balances = list_unrecognized_tax_benefit_balances()
        >>> first_id = balances[0]["id"]
        >>> amount_thousands = get_unrecognized_tax_benefit_balance_by_id(first_id)
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_thousands
            FROM unrecognized_tax_benefits
            WHERE id = ?;
            """,
            (balance_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No unrecognized tax benefit balance found for id={balance_id}")
        return row[0]  # integer amount in thousands of dollars
