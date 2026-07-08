import sqlite3
from typing import Dict, List, Tuple, Union

"""
Augmented tools operating on the synthetic_finance.db database that was
created by synthetic_db_generator_augmented.py.

The schema (recap):

    companies(company_id INTEGER PK, company_name TEXT UNIQUE)
    year_buckets(bucket_id INTEGER PK, company_id INTEGER, bucket_label TEXT)
    maturity_components(component_id INTEGER PK, bucket_id INTEGER,
                        component_type TEXT, amount REAL)

Amounts are expressed in *millions of U.S. dollars*.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *not* exposed to the agent
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()) -> Union[Tuple, None]:
    """Execute *query* and return the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_available_companies() -> List[str]:
    """Return a list with the official names of all companies present."""
    rows = _fetch_all("SELECT company_name FROM companies ORDER BY company_name")
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> int:
    """Translate *company_name* into its numeric primary key."""
    row = _fetch_one(
        "SELECT company_id FROM companies WHERE lower(company_name)=lower(?)", (company_name,)
    )
    if row is None:
        raise ValueError(f"Unknown company: {company_name}")
    return int(row[0])


def fetch_maturity_components(company_id: int, bucket_label: str) -> Dict[str, float]:
    """
    Retrieve the breakdown of *component_type* → amount for a given company and
    maturity *bucket_label* (e.g. "2019", "total").

    Returns a mapping such as {"debt": 3040.2, "lease": 337.8}.
    """
    query = (
        """
        SELECT mc.component_type, mc.amount
          FROM maturity_components mc
          JOIN year_buckets yb ON yb.bucket_id = mc.bucket_id
         WHERE yb.company_id = ?
           AND lower(yb.bucket_label) = lower(?)
        """
    )
    rows = _fetch_all(query, (company_id, bucket_label))
    if not rows:
        raise ValueError(
            f"No maturity data found for company_id={company_id}, bucket='{bucket_label}'."
        )
    return {component: float(amount) for component, amount in rows}


def compute_bucket_total(company_id: int, bucket_label: str) -> float:
    """Return the **sum** of all maturity components for the requested bucket."""
    comps = fetch_maturity_components(company_id, bucket_label)
    return round(sum(comps.values()), 2)


def compute_company_total_maturities(company_id: int) -> float:
    """Shortcut to obtain the grand total row for the company."""
    return compute_bucket_total(company_id, "total")


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Utility to format *part* vs. *whole* as a percentage string (e.g. "16.2%")"""
    if whole == 0:
        raise ZeroDivisionError("'whole' argument cannot be zero.")
    pct = round(part / whole * 100, decimals)
    if decimals > 0:
        return f"{pct:.{decimals}f}%"
    return f"{int(pct)}%"

# ---------------------------------------------------------------------------
# "Distractor" tools – semantically valid yet **not needed** for the answer.
# These might lure a poorly-reasoning agent down the wrong path.
# ---------------------------------------------------------------------------

def fetch_random_company_maturity(bucket_label: str) -> float:
    """
    Return the bucket total for **a random airline** (may or may not be the one
    mentioned in the question).  Potentially misleading.
    """
    import random  # local import to avoid polluting the module namespace

    names = list_available_companies()
    random_company = random.choice(names)
    cid = get_company_id(random_company)
    return compute_bucket_total(cid, bucket_label)
