import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Any

"""
Augmented tool-set giving structured, high-level access to the synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

All public functions are meant to be used by an LLM agent via the HuggingFace
`smlagents` ToolCallingAgent interface.  Internal helpers (prefixed with an
underscore) are NOT part of the public tool API and therefore MUST NOT be
invoked by the agent directly.
"""

# ---------------------------------------------------------------------------
# Configuration – path to the SQLite file that holds the augmented data
# ---------------------------------------------------------------------------
DB_FILE = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple[Any, ...] = tuple()) -> List[Tuple]:
    """Execute *sql* with *params* and return all fetched rows."""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

# NOTE: Every public function includes a short, human-readable docstring – this
# will be exposed to the LLM so that it can choose which tool to employ.


def search_companies(keyword: str) -> List[Dict[str, Any]]:
    """Return a list of companies whose name contains *keyword* (case-insensitive).
    Each item is a dict: {"company_id": int, "name": str}.

    Example:
        >>> search_companies("Entergy")
        [{"company_id": 1, "name": "Entergy New Orleans"}, ...]
    """
    like_pattern = f"%{keyword.lower()}%"
    rows = _run_query(
        """
        SELECT id, name FROM companies
        WHERE LOWER(name) LIKE ?
        ORDER BY name ASC;
        """,
        (like_pattern,),
    )
    return [{"company_id": cid, "name": name} for cid, name in rows]


def get_company_accounts(company_id: int, account_type: str | None = None) -> List[Dict[str, Any]]:
    """Return all accounts that belong to the specified *company_id*.
    If *account_type* is provided (e.g. "Money Pool"), the results are filtered
    accordingly.  Each element looks like::

        {"account_id": 5, "account_type": "Money Pool", "code": "ENO_MP_001", "description": "..."}
    """
    if account_type is None:
        rows = _run_query(
            """
            SELECT id, account_type, account_code, description
            FROM accounts
            WHERE company_id = ?
            ORDER BY account_type ASC, id ASC;
            """,
            (company_id,),
        )
    else:
        rows = _run_query(
            """
            SELECT id, account_type, account_code, description
            FROM accounts
            WHERE company_id = ? AND account_type = ?
            ORDER BY id ASC;
            """,
            (company_id, account_type),
        )
    return [
        {
            "account_id": aid,
            "account_type": atype,
            "code": acode,
            "description": desc,
        }
        for aid, atype, acode, desc in rows
    ]


def list_money_pool_account_ids(company_id: int) -> List[int]:
    """Shortcut returning *only* the account IDs for money-pool accounts of the
    given *company_id*.  If none exist, an empty list is returned."""
    rows = _run_query(
        """
        SELECT id FROM accounts
        WHERE company_id = ? AND account_type = 'Money Pool';
        """,
        (company_id,),
    )
    return [r[0] for r in rows]


def get_account_yearly_balance(account_id: int, year: int) -> int:
    """Return the receivable balance (in thousands of dollars) for *account_id* in
    the specified *year*.

    Example:
        >>> get_account_yearly_balance(7, 2016)
        14215
    """
    rows = _run_query(
        """
        SELECT amount_thousands
        FROM receivable_balances
        WHERE account_id = ? AND year = ?;
        """,
        (account_id, year),
    )
    if not rows:
        raise ValueError(f"No balance recorded for account {account_id} in {year}.")
    # Primary key guarantees unique row
    return rows[0][0]


def get_account_balances_range(account_id: int, start_year: int, end_year: int) -> Dict[int, int]:
    """Return a mapping *year → amount_thousands* for every year between *start_year*
    and *end_year* (inclusive) for the specified *account_id*.  Missing years are
    omitted from the result.
    """
    rows = _run_query(
        """
        SELECT year, amount_thousands
        FROM receivable_balances
        WHERE account_id = ? AND year BETWEEN ? AND ?
        ORDER BY year ASC;
        """,
        (account_id, start_year, end_year),
    )
    return {year: amt for year, amt in rows}


def compute_year_over_year_change(account_id: int, base_year: int, compare_year: int) -> int:
    """Return the change (compare_year minus base_year) for *account_id*.
    Positive means an increase; negative means decrease."""
    amt_base = get_account_yearly_balance(account_id, base_year)
    amt_compare = get_account_yearly_balance(account_id, compare_year)
    return amt_compare - amt_base


# ---------------------------------------------------------------------------
# Decoy / distraction tools -------------------------------------------------
# ---------------------------------------------------------------------------

def get_credit_facility_outstanding(company_id: int, year: int) -> int:
    """Return the outstanding balance (in thousands) for a *credit facility* account
    of *company_id* in *year*.  Zero is returned if no specific entry exists.

    This information is NOT required to answer the money-pool receivables
    question but is provided to broaden the tool space.
    """
    # Locate credit-facility account (pick the first if multiple)
    rows = _run_query(
        """
        SELECT id FROM accounts
        WHERE company_id = ? AND account_type = 'Credit Facility'
        ORDER BY id ASC LIMIT 1;
        """,
        (company_id,),
    )
    if not rows:
        return 0
    account_id = rows[0][0]

    bal_rows = _run_query(
        """
        SELECT amount_thousands FROM receivable_balances
        WHERE account_id = ? AND year = ?;
        """,
        (account_id, year),
    )
    return bal_rows[0][0] if bal_rows else 0



def list_all_account_types() -> List[str]:
    """Return a deduplicated, sorted list of every account_type present in the DB.
    Purely informational; may distract from the main path to the answer."""
    rows = _run_query(
        "SELECT DISTINCT account_type FROM accounts ORDER BY account_type ASC;"
    )
    return [r[0] for r in rows]