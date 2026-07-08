import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location used by the db generator


def _get_connection(db_path: Optional[str] = None):
    """Helper to create a read-only SQLite connection."""
    path = db_path or DB_PATH
    # URI trick to open read-only; if file doesn’t exist caller will get clear error
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def fetch_total_debt_repurchase_cost(fiscal_year: int, db_path: Optional[str] = None) -> float:
    """
    Return the *total* debt repurchase cost (in millions USD) for the given fiscal
    year. The value comes from the synthetic_finance database.
    """
    query = """
        SELECT amount_million FROM debt_repurchase_costs
         WHERE fiscal_year = ? AND category = 'total';
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(query, (fiscal_year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total cost entry found for fiscal year {fiscal_year}")
        return row[0]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def fetch_component_debt_repurchase_cost(
    fiscal_year: int, component: str, db_path: Optional[str] = None
) -> float:
    """
    Return the debt repurchase cost (in millions USD) for a specific component
    (e.g., "noncash interest rate swap losses") for the given fiscal year.

    The caller must provide the *exact* component name as stored in the DB.
    """
    query = """
        SELECT amount_million FROM debt_repurchase_costs
         WHERE fiscal_year = ? AND category = ?;
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(query, (fiscal_year, component))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cost entry found for component '{component}' in fiscal year {fiscal_year}"
            )
        return row[0]
