import sqlite3
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
#  INTERNAL CONFIGURATION & HELPERS
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # All augmented tools work over this file


def _fetch_one(query: str, params: tuple = ()) -> Optional[Union[int, float, str]]:
    """Run a query that is expected to return a single scalar value (first column
    of the first row).  Returns None if the query yields no rows.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a query and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
#  PUBLIC TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

# 1) Basic look-ups -----------------------------------------------------------

def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the internal numeric ID of a company given its name."""
    q = "SELECT id FROM companies WHERE name = ?"
    return _fetch_one(q, (company_name,))


def list_all_company_names() -> List[str]:
    """Return a list of *all* company names present in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]

# 2) Period / meta information ----------------------------------------------

def get_current_obligation_period(company_id: int) -> Optional[str]:
    """Return the period label (e.g. "2010") that represents the *current* bucket
    for the specified company.  The mapping is stored in the company_settings
    table under the key 'current_period'.
    """
    q = """
        SELECT setting_val
        FROM company_settings
        WHERE company_id = ? AND setting_key = 'current_period'
    """
    return _fetch_one(q, (company_id,))


def list_all_period_labels() -> List[str]:
    """Return every period label defined in the periods dimension table."""
    rows = _fetch_all("SELECT label FROM periods ORDER BY id")
    return [r[0] for r in rows]

# 3) Lease type helpers -------------------------------------------------------

def get_lease_type_id_by_name(lease_type_name: str) -> Optional[int]:
    """Translate a lease-type string (e.g. 'operating') into its internal ID."""
    q = "SELECT id FROM lease_types WHERE name = ?"
    return _fetch_one(q, (lease_type_name,))


def list_available_lease_types() -> List[str]:
    """Enumerate the names of all lease types contained in the DB."""
    rows = _fetch_all("SELECT name FROM lease_types ORDER BY id")
    return [r[0] for r in rows]

# 4) Fact-table access --------------------------------------------------------

def get_lease_obligation(company_id: int, lease_type: str, period: str) -> Optional[float]:
    """Retrieve the lease obligation (in millions USD) for *one* company / lease
    type / period triple.  Returns None if no record exists.
    """
    q = """
        SELECT lo.amount_millions
        FROM lease_obligations AS lo
        JOIN lease_types  AS lt ON lt.id = lo.lease_type_id
        JOIN periods      AS p  ON p.id  = lo.period_id
        WHERE lo.company_id = ? AND lt.name = ? AND p.label = ?
    """
    return _fetch_one(q, (company_id, lease_type, period))


def get_total_lease_obligation(company_id: int, lease_type: str) -> Optional[float]:
    """Shortcut helper that looks up the obligation for the special 'total'
    period.  Implemented so that an agent does not need to know which label to
    query.
    """
    return get_lease_obligation(company_id, lease_type, "total")

# 5) Distractor / supplemental utilities -------------------------------------

def get_average_operating_lease_obligation(company_id: int) -> Optional[float]:
    """Return the *average* operating lease obligation across all *non-total*
    periods for the given company.  This tool is *not* needed to answer the
    question but may lure a shallow agent down an incorrect path.
    """
    q = """
        SELECT AVG(lo.amount_millions)
        FROM lease_obligations AS lo
        JOIN lease_types AS lt ON lt.id = lo.lease_type_id
        JOIN periods     AS p  ON p.id  = lo.period_id
        WHERE lo.company_id = ? AND lt.name = 'operating' AND p.label != 'total'
    """
    return _fetch_one(q, (company_id,))


def get_capital_lease_obligation(company_id: int, period: str) -> Optional[float]:
    """Return the *capital* lease obligation instead of operating.  Provided as a
    red-herring tool.
    """
    return get_lease_obligation(company_id, "capital", period)
